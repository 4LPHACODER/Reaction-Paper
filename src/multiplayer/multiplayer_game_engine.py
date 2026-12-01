"""Authoritative competitive multiplayer game engine."""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID, uuid4

from src.core.enums import (
    ExpressionLabel,
    FailureReason,
    RoundResultStatus,
    ValidationStatus,
)
from src.game.player import Player, validate_player_name
from src.game.scoring import ScoringSystem
from src.multiplayer.multiplayer_fair_play import evaluate_scoring_gate
from src.multiplayer.multiplayer_game_config import (
    MultiplayerCompetitionMode,
    MultiplayerGameConfig,
)
from src.multiplayer.multiplayer_game_state import MultiplayerGameState, assert_transition
from src.multiplayer.multiplayer_round_manager import MultiplayerRoundManager
from src.multiplayer.multiplayer_scoring import MultiplayerScoring
from src.multiplayer.multiplayer_timer import MultiplayerTimer
from src.multiplayer.player_detection_result import PlayerDetectionResult
from src.multiplayer.reaction_race import RaceModeStrategy
from src.multiplayer.reaction_survival import SurvivalModeStrategy
from src.multiplayer.winner_manager import WinnerDeclaration, declare_winners
from src.results.multiplayer_player_result import MultiplayerPlayerResult
from src.results.multiplayer_round_result import MultiplayerRoundResult, PlayerRoundResult

Clock = Callable[[], float]

_VALIDATION_TO_FAILURE: dict[ValidationStatus, FailureReason] = {
    ValidationStatus.INCORRECT: FailureReason.INCORRECT_EXPRESSION,
    ValidationStatus.INSUFFICIENT_SCORE: FailureReason.INSUFFICIENT_SCORE,
    ValidationStatus.NO_FACE: FailureReason.NO_FACE,
    ValidationStatus.AMBIGUOUS: FailureReason.AMBIGUOUS,
    ValidationStatus.MULTIPLE_FACES: FailureReason.AMBIGUOUS,
    ValidationStatus.UNSTABLE: FailureReason.UNKNOWN,
    ValidationStatus.IDLE: FailureReason.UNKNOWN,
    ValidationStatus.HOLDING: FailureReason.UNKNOWN,
}


@dataclass
class MultiplayerCompetitor:
    player_id: UUID
    player_name: str
    slot_number: int
    capture_consent: bool = False
    total_score: int = 0
    correct_reactions: int = 0
    incorrect_reactions: int = 0
    timeouts: int = 0
    lives: int = 3
    eliminated: bool = False
    success_times: list[float] = field(default_factory=list)


@dataclass
class _PlayerRoundState:
    locked: bool = False
    provisional: PlayerRoundResult | None = None
    validation_armed: bool = False
    neutral_hold_started: float | None = None
    last_validation: ValidationStatus = ValidationStatus.IDLE
    last_detection: PlayerDetectionResult | None = None


@dataclass(frozen=True)
class EngineEvent:
    name: str
    data: dict[str, Any] = field(default_factory=dict)


class MultiplayerGameEngineListener(Protocol):
    def on_engine_event(self, event: EngineEvent) -> None: ...


@dataclass
class MultiplayerEngineSnapshot:
    state: MultiplayerGameState
    round_id: UUID | None
    round_number: int
    total_rounds: int
    target_expression: ExpressionLabel | None
    countdown_remaining: float | None
    remaining_seconds: float | None
    competitors: tuple[MultiplayerCompetitor, ...]
    game_over: bool
    round_invalidated: bool


class MultiplayerGameEngine:
    """Synchronized multi-player rounds with per-player result locking."""

    def __init__(
        self,
        config: MultiplayerGameConfig,
        *,
        scoring: MultiplayerScoring | None = None,
        clock: Clock | None = None,
        listener: MultiplayerGameEngineListener | None = None,
    ) -> None:
        self._config = config
        self._clock = clock or time.monotonic
        self._listener = listener
        self._scoring = scoring or MultiplayerScoring.from_settings(
            enable_first_reaction_bonus=config.enable_first_reaction_bonus,
            first_reaction_bonus_points=config.first_reaction_bonus_points,
        )
        self._mode = (
            SurvivalModeStrategy()
            if config.mode == MultiplayerCompetitionMode.SURVIVAL
            else RaceModeStrategy()
        )

        self._state = MultiplayerGameState.IDLE
        self._session_id: UUID | None = None
        self._round_manager: MultiplayerRoundManager | None = None
        self._timer: MultiplayerTimer | None = None
        self._competitors: list[MultiplayerCompetitor] = []
        self._round_states: dict[UUID, _PlayerRoundState] = {}
        self._round_id: UUID | None = None
        self._round_started_at: float | None = None
        self._round_results: list[MultiplayerRoundResult] = []
        self._current_round_result: MultiplayerRoundResult | None = None
        self._round_invalidated = False
        self._transition_deadline: float | None = None
        self._winner: WinnerDeclaration | None = None
        self._pending_events: list[EngineEvent] = []
        self._started_at: datetime | None = None

    @property
    def state(self) -> MultiplayerGameState:
        return self._state

    @property
    def round_id(self) -> UUID | None:
        return self._round_id

    @property
    def round_results(self) -> list[MultiplayerRoundResult]:
        return list(self._round_results)

    @property
    def winner(self) -> WinnerDeclaration | None:
        return self._winner

    def drain_events(self) -> list[EngineEvent]:
        events = list(self._pending_events)
        self._pending_events.clear()
        return events

    def acknowledge_round_results(self, now: float | None = None) -> None:
        """Skip the post-round feedback delay (UI continue)."""
        if self._state != MultiplayerGameState.RESULTS_READY:
            return
        current = now if now is not None else self._clock()
        self._transition_deadline = current

    def build_game_result(self) -> object | None:
        from src.results.multiplayer_game_result import MultiplayerGameResult

        if self._state != MultiplayerGameState.GAME_OVER or self._session_id is None:
            return None
        rank_by_id: dict[UUID, int] = {}
        winner_ids: tuple[UUID, ...] = ()
        joint = False
        if self._winner is not None:
            winner_ids = self._winner.winner_ids
            joint = self._winner.joint_win
            rank_by_id = {entry.player_id: entry.rank for entry in self._winner.rankings}
        summaries = self.build_player_summaries()
        players = [
            MultiplayerPlayerResult(
                player_id=s.player_id,
                player_name=s.player_name,
                slot_number=s.slot_number,
                total_score=s.total_score,
                correct_reactions=s.correct_reactions,
                incorrect_reactions=s.incorrect_reactions,
                timeout_count=s.timeout_count,
                average_reaction_time=s.average_reaction_time,
                fastest_reaction_time=s.fastest_reaction_time,
                longest_streak=s.longest_streak,
                lives_remaining=s.lives_remaining,
                eliminated=s.eliminated,
                final_rank=rank_by_id.get(s.player_id),
                capture_consent=s.capture_consent,
            )
            for s in summaries
        ]
        total_rounds = self._round_manager.total_rounds if self._round_manager else 0
        return MultiplayerGameResult(
            session_id=self._session_id,
            competition_mode=self._config.mode,
            difficulty=self._config.difficulty.level,
            started_at=self._started_at or datetime.now(UTC),
            completed_at=datetime.now(UTC),
            total_rounds=total_rounds,
            completed_rounds=len(self._round_results),
            winner_ids=winner_ids,
            joint_win=joint,
            player_results=players,
            round_results=list(self._round_results),
        )

    def snapshot(self) -> MultiplayerEngineSnapshot:
        remaining: float | None = None
        if self._timer is not None and self._state in {
            MultiplayerGameState.ROUND_ACTIVE,
            MultiplayerGameState.PAUSED,
        }:
            remaining = self._timer.round_timer.remaining_seconds
        return MultiplayerEngineSnapshot(
            state=self._state,
            round_id=self._round_id,
            round_number=self._round_manager.current_round if self._round_manager else 0,
            total_rounds=self._round_manager.total_rounds if self._round_manager else 0,
            target_expression=(
                self._round_manager.current_challenge if self._round_manager else None
            ),
            countdown_remaining=self._timer.countdown_remaining if self._timer else None,
            remaining_seconds=remaining,
            competitors=tuple(self._competitors),
            game_over=self._state == MultiplayerGameState.GAME_OVER,
            round_invalidated=self._round_invalidated,
        )

    def start_match_setup(self) -> None:
        self._go(MultiplayerGameState.MATCH_SETUP)

    def configure_match(
        self,
        player_names: Sequence[str],
        *,
        capture_consents: Sequence[bool] | None = None,
        player_ids: Sequence[UUID] | None = None,
        session_id: UUID | None = None,
    ) -> UUID:
        if self._state not in {
            MultiplayerGameState.IDLE,
            MultiplayerGameState.MATCH_SETUP,
            MultiplayerGameState.GAME_OVER,
        }:
            raise RuntimeError("Cannot configure match in the current state")
        if self._state == MultiplayerGameState.IDLE:
            self._go(MultiplayerGameState.MATCH_SETUP)
        if len(player_names) < 2:
            raise ValueError("multiplayer requires at least two players")

        consents = list(capture_consents or [False] * len(player_names))
        ids = list(player_ids) if player_ids is not None else [None] * len(player_names)
        self._session_id = session_id or uuid4()
        self._started_at = datetime.now(UTC)
        self._competitors.clear()
        for index, name in enumerate(player_names, start=1):
            normalized = validate_player_name(name)
            pid = ids[index - 1] if index - 1 < len(ids) and ids[index - 1] is not None else None
            player = (
                Player(
                    player_id=pid,
                    player_name=normalized,
                    session_id=self._session_id,
                )
                if pid is not None
                else Player.create(normalized, session_id=self._session_id)
            )
            self._competitors.append(
                MultiplayerCompetitor(
                    player_id=player.player_id,
                    player_name=player.player_name,
                    slot_number=index,
                    capture_consent=consents[index - 1] if index - 1 < len(consents) else False,
                    lives=self._config.starting_lives,
                )
            )

        self._round_manager = MultiplayerRoundManager.from_config(self._config)
        self._round_results.clear()
        self._winner = None
        self._go(MultiplayerGameState.READY)
        self._emit("match_configured", session_id=str(self._session_id))
        assert self._session_id is not None
        return self._session_id

    def mark_ready(self) -> None:
        if self._state == MultiplayerGameState.MATCH_SETUP:
            self._go(MultiplayerGameState.READY)

    def start_countdown(self) -> None:
        if self._round_manager is None:
            raise RuntimeError("Match is not configured")
        self._ensure_timer()
        assert self._timer is not None
        self._timer.reset_countdown()
        self._go(MultiplayerGameState.COUNTDOWN)
        self._emit("countdown_started")

    def advance_countdown(self, delta_seconds: float) -> None:
        if self._state != MultiplayerGameState.COUNTDOWN or self._timer is None:
            return
        if self._timer.advance_countdown(delta_seconds):
            self._begin_round()

    def begin_round(self) -> None:
        """Start the active challenge immediately (skips countdown)."""
        self._begin_round()

    def _begin_round(self) -> None:
        if self._round_manager is None:
            raise RuntimeError("Match is not configured")
        duration = self._round_manager.current_duration_seconds()
        self._round_id = uuid4()
        self._round_invalidated = False
        self._current_round_result = None
        self._scoring.begin_round()
        self._round_states = {
            competitor.player_id: _PlayerRoundState(
                validation_armed=not self._config.require_neutral_reset,
            )
            for competitor in self._active_competitors()
        }
        self._ensure_timer()
        assert self._timer is not None
        self._timer.start_round(duration)
        self._round_started_at = self._clock()
        self._go(MultiplayerGameState.ROUND_ACTIVE)
        self._emit(
            "round_started",
            round_id=str(self._round_id),
            target=self._round_manager.current_challenge.value,
        )

    def on_player_detection(
        self,
        result: PlayerDetectionResult,
        *,
        now: float | None = None,
    ) -> None:
        current = now if now is not None else self._clock()
        competitor = self._competitor_by_id(result.player_id)
        if competitor is None or competitor.eliminated:
            return
        if self._state != MultiplayerGameState.ROUND_ACTIVE:
            return

        round_state = self._round_states.get(result.player_id)
        if round_state is None or round_state.locked:
            return

        debug_rid = result.debug.get("round_id")
        if (
            debug_rid is not None
            and self._round_id is not None
            and str(debug_rid) != str(self._round_id)
        ):
            return

        round_state.last_detection = result
        round_state.last_validation = result.validation_status

        timer = self._timer.round_timer if self._timer else None
        decision = evaluate_scoring_gate(
            game_state=self._state,
            validation_armed=round_state.validation_armed,
            round_timed_out=bool(timer and timer.timed_out),
            paused=self._state == MultiplayerGameState.PAUSED,
            ambiguous=result.validation_status
            in {ValidationStatus.AMBIGUOUS, ValidationStatus.MULTIPLE_FACES},
            validation_status=result.validation_status,
        )
        if not decision.allow_scoring:
            if not round_state.validation_armed:
                self._update_neutral_reset(result, round_state, current)
            return

        if result.validation_status == ValidationStatus.CORRECT:
            self._lock_player_success(result, competitor, round_state, current)
            self._maybe_finalize_round(current)
            return

    def poll_round(self, now: float | None = None) -> bool:
        """Poll shared timer; finalize when everyone is resolved or time expires."""
        if self._state != MultiplayerGameState.ROUND_ACTIVE or self._timer is None:
            return False
        current = now if now is not None else self._clock()
        timed_out = self._timer.poll_round(now=current)
        if timed_out or self._all_active_locked():
            self._finalize_round(current, due_to_timeout=timed_out)
            return timed_out
        return False

    def pause(self) -> None:
        if self._state != MultiplayerGameState.ROUND_ACTIVE:
            return
        if self._timer is not None:
            self._timer.pause_round()
        self._go(MultiplayerGameState.PAUSED)
        self._emit("paused")

    def resume(self) -> None:
        if self._state != MultiplayerGameState.PAUSED:
            return
        if not self._config.enable_countdown_every_round:
            if self._timer is not None:
                self._timer.resume_round()
            self._go(MultiplayerGameState.ROUND_ACTIVE)
            self._emit("resumed")
            return
        self._ensure_timer()
        assert self._timer is not None
        self._timer.reset_countdown()
        self._go(MultiplayerGameState.COUNTDOWN)
        self._emit("resume_countdown")

    def invalidate_round(self, *, reason: str = "ambiguous") -> None:
        if self._state not in {
            MultiplayerGameState.ROUND_ACTIVE,
            MultiplayerGameState.ROUND_FINALIZING,
            MultiplayerGameState.RESULTS_READY,
        }:
            return
        self._round_invalidated = True
        if self._timer is not None:
            self._timer.cancel()
        self._go(MultiplayerGameState.ROUND_TRANSITION)
        self._emit("round_invalidated", reason=reason)

    def rollback_last_round(self) -> bool:
        if not self._round_results:
            return False
        self._round_results.pop()
        if self._round_manager is not None and self._round_manager.current_round > 1:
            self._round_manager._index -= 1  # noqa: SLF001
        self._round_invalidated = False
        self._current_round_result = None
        self._go(MultiplayerGameState.READY)
        self._emit("round_rollback")
        return True

    def advance_after_transition(self, now: float | None = None) -> None:
        current = now if now is not None else self._clock()
        if self._state == MultiplayerGameState.RESULTS_READY:
            if self._transition_deadline is None:
                self._transition_deadline = current + self._config.round_feedback_seconds
                return
            if current < self._transition_deadline:
                return
            self._transition_deadline = None
            self._go(MultiplayerGameState.ROUND_TRANSITION)
            self._transition_deadline = current + self._config.round_transition_seconds
            return

        if self._state != MultiplayerGameState.ROUND_TRANSITION:
            return
        if self._transition_deadline is None:
            self._transition_deadline = current + self._config.round_transition_seconds
            return
        if current < self._transition_deadline:
            return
        self._transition_deadline = None

        if self._round_invalidated:
            self._round_invalidated = False
            if self._should_end_match():
                self._finish_match()
            elif self._config.enable_countdown_every_round:
                self.start_countdown()
            else:
                self._begin_round()
            return

        assert self._round_manager is not None
        if self._should_end_match():
            self._finish_match()
            return
        if self._round_manager.advance():
            if self._config.enable_countdown_every_round:
                self.start_countdown()
            else:
                self._begin_round()
        else:
            self._finish_match()

    def build_player_summaries(self) -> list[MultiplayerPlayerResult]:
        entries = []
        for competitor in self._competitors:
            avg = ScoringSystem.average_reaction_time(competitor.success_times)
            fastest = min(competitor.success_times) if competitor.success_times else None
            scoring = self._scoring.for_player(competitor.player_id)
            entries.append(
                MultiplayerPlayerResult(
                    player_id=competitor.player_id,
                    player_name=competitor.player_name,
                    slot_number=competitor.slot_number,
                    total_score=competitor.total_score,
                    correct_reactions=competitor.correct_reactions,
                    incorrect_reactions=competitor.incorrect_reactions,
                    timeout_count=competitor.timeouts,
                    average_reaction_time=avg,
                    fastest_reaction_time=fastest,
                    longest_streak=scoring.longest_streak,
                    lives_remaining=competitor.lives if self._config.mode else None,
                    eliminated=competitor.eliminated,
                    final_rank=None,
                    capture_consent=competitor.capture_consent,
                )
            )
        return entries

    def _lock_player_success(
        self,
        result: PlayerDetectionResult,
        competitor: MultiplayerCompetitor,
        round_state: _PlayerRoundState,
        now: float,
    ) -> None:
        if round_state.locked or self._round_manager is None or self._timer is None:
            return
        round_state.locked = True
        remaining = self._timer.round_timer.remaining_seconds
        reaction = None
        if self._round_started_at is not None:
            reaction = now - self._round_started_at

        breakdown, first_bonus = self._scoring.score_round(
            competitor.player_id,
            RoundResultStatus.CORRECT,
            remaining_seconds=remaining,
            total_seconds=self._round_manager.current_duration_seconds(),
        )
        total = breakdown.total_score
        competitor.total_score += total
        competitor.correct_reactions += 1
        if reaction is not None:
            competitor.success_times.append(reaction)

        round_state.provisional = PlayerRoundResult(
            player_id=competitor.player_id,
            player_name=competitor.player_name,
            slot_number=competitor.slot_number,
            detected_expression=result.detected_expression,
            expression_match_score=result.match_score,
            is_correct=True,
            result_status=RoundResultStatus.CORRECT,
            failure_reason=FailureReason.NONE,
            reaction_time_seconds=reaction,
            remaining_time_seconds=remaining,
            base_score=breakdown.base_score,
            speed_bonus=breakdown.speed_bonus,
            streak_bonus=breakdown.streak_bonus,
            first_reaction_bonus=first_bonus,
            total_score=total,
            locked=True,
        )
        self._emit("player_locked", player_id=str(competitor.player_id))

    def _maybe_finalize_round(self, now: float) -> None:
        if self._all_active_locked():
            self._finalize_round(now, due_to_timeout=False)

    def _finalize_round(self, now: float, *, due_to_timeout: bool) -> None:
        if self._state != MultiplayerGameState.ROUND_ACTIVE or self._round_manager is None:
            return
        if self._session_id is None or self._round_id is None:
            return

        self._go(MultiplayerGameState.ROUND_FINALIZING)
        player_rows: list[PlayerRoundResult] = []
        duration = self._round_manager.current_duration_seconds()

        for competitor in self._active_competitors():
            round_state = self._round_states.get(competitor.player_id)
            if round_state is None:
                continue
            if round_state.locked and round_state.provisional is not None:
                player_rows.append(round_state.provisional)
                continue

            failure = FailureReason.UNKNOWN
            detection = round_state.last_detection
            if detection is not None:
                failure = _VALIDATION_TO_FAILURE.get(
                    detection.validation_status,
                    FailureReason.UNKNOWN,
                )
            breakdown, first_bonus = self._scoring.score_round(
                competitor.player_id,
                RoundResultStatus.TIMEOUT,
                total_seconds=duration,
            )
            competitor.timeouts += 1
            if failure == FailureReason.INCORRECT_EXPRESSION:
                competitor.incorrect_reactions += 1
            competitor.total_score += breakdown.total_score

            if not self._round_invalidated:
                competitor.lives = self._mode.lives_after_round(
                    current_lives=competitor.lives,
                    status=RoundResultStatus.TIMEOUT,
                    round_invalidated=False,
                )
                competitor.eliminated = self._mode.is_eliminated(competitor.lives)

            player_rows.append(
                PlayerRoundResult(
                    player_id=competitor.player_id,
                    player_name=competitor.player_name,
                    slot_number=competitor.slot_number,
                    detected_expression=(
                        detection.detected_expression if detection is not None else None
                    ),
                    expression_match_score=detection.match_score if detection else None,
                    is_correct=False,
                    result_status=RoundResultStatus.TIMEOUT,
                    failure_reason=failure if due_to_timeout else failure,
                    reaction_time_seconds=None,
                    remaining_time_seconds=0.0 if due_to_timeout else None,
                    base_score=breakdown.base_score,
                    speed_bonus=breakdown.speed_bonus,
                    streak_bonus=breakdown.streak_bonus,
                    first_reaction_bonus=first_bonus,
                    total_score=breakdown.total_score,
                    locked=True,
                )
            )

        round_result = MultiplayerRoundResult(
            round_id=self._round_id,
            round_number=self._round_manager.current_round,
            session_id=self._session_id,
            target_expression=self._round_manager.current_challenge,
            round_duration_seconds=duration,
            invalidated=self._round_invalidated,
            player_results=tuple(player_rows),
            completed_at=datetime.now(UTC),
        )
        self._current_round_result = round_result
        if not self._round_invalidated:
            self._round_results.append(round_result)
        self._go(MultiplayerGameState.RESULTS_READY)
        self._transition_deadline = now + self._config.round_feedback_seconds
        self._emit("results_ready", round_id=str(self._round_id), timeout=due_to_timeout)

    def _finish_match(self) -> None:
        ranking_input = [
            {
                "player_id": c.player_id,
                "slot_number": c.slot_number,
                "total_score": c.total_score,
                "correct_reactions": c.correct_reactions,
                "average_reaction_time": ScoringSystem.average_reaction_time(c.success_times),
                "lives": c.lives,
                "eliminated": c.eliminated,
            }
            for c in self._competitors
        ]
        self._winner = declare_winners(mode=self._config.mode, players=ranking_input)
        self._go(MultiplayerGameState.GAME_OVER)
        self._emit("game_over", winners=[str(w) for w in self._winner.winner_ids])

    def _should_end_match(self) -> bool:
        assert self._round_manager is not None
        active = sum(1 for c in self._competitors if not c.eliminated)
        return self._mode.should_end_match(
            rounds_completed=len(self._round_results),
            total_rounds=self._round_manager.total_rounds,
            active_players=active,
        )

    def _active_competitors(self) -> list[MultiplayerCompetitor]:
        return [c for c in self._competitors if not c.eliminated]

    def _all_active_locked(self) -> bool:
        active = self._active_competitors()
        if not active:
            return True
        return all(self._round_states[c.player_id].locked for c in active)

    def _competitor_by_id(self, player_id: UUID) -> MultiplayerCompetitor | None:
        for competitor in self._competitors:
            if competitor.player_id == player_id:
                return competitor
        return None

    def _update_neutral_reset(
        self,
        result: PlayerDetectionResult,
        round_state: _PlayerRoundState,
        now: float,
    ) -> None:
        neutral = result.detected_expression == ExpressionLabel.NEUTRAL
        low_target = result.match_score < self._config.neutral_target_score_max
        if not neutral and not low_target:
            round_state.neutral_hold_started = None
            return
        if round_state.neutral_hold_started is None:
            round_state.neutral_hold_started = now
            return
        held_ms = (now - round_state.neutral_hold_started) * 1000.0
        if held_ms >= self._config.neutral_reset_hold_ms:
            round_state.validation_armed = True
            round_state.neutral_hold_started = None
            self._emit("validation_armed", player_id=str(result.player_id))

    def _ensure_timer(self) -> None:
        if self._timer is None and self._round_manager is not None:
            self._timer = MultiplayerTimer(
                countdown_seconds=self._config.countdown_seconds,
                round_duration_seconds=self._round_manager.current_duration_seconds(),
                clock=self._clock,
            )

    def _go(self, target: MultiplayerGameState) -> None:
        assert_transition(self._state, target)
        previous = self._state
        self._state = target
        self._emit("state_changed", from_state=previous.value, to_state=target.value)

    def _emit(self, name: str, **data: Any) -> None:
        event = EngineEvent(name, dict(data))
        self._pending_events.append(event)
        if self._listener is not None:
            self._listener.on_engine_event(event)
