"""Authoritative single-player gameplay finite-state machine."""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID, uuid4

import numpy as np

from src.ai.detection_result import DetectionResult
from src.core.enums import (
    ExpressionLabel,
    FailureReason,
    GameState,
    RoundResultStatus,
    ValidationStatus,
)
from src.game.challenges import ChallengeGenerator
from src.game.difficulty import DifficultyConfig
from src.game.game_state import assert_transition
from src.game.player import Player, validate_player_name
from src.game.round_manager import RoundManager
from src.game.scoring import RoundScoreBreakdown, ScoringSystem
from src.game.session import GameSession
from src.game.timer import RoundTimer
from src.results.round_result import RoundResult
from src.utils.logger import get_logger

Clock = Callable[[], float]
logger = get_logger("game_engine")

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


@dataclass(frozen=True)
class GameEngineConfig:
    """Runtime gameplay parameters for a single engine instance."""

    countdown_seconds: float = 3.0
    round_transition_seconds: float = 1.5
    round_feedback_seconds: float = 0.5
    require_neutral_reset: bool = False
    neutral_reset_hold_ms: int = 500
    neutral_target_score_max: float = 0.25
    challenge_seed: int | None = None
    allow_consecutive_same_challenge: bool = False
    enable_countdown_every_round: bool = False
    enable_pre_round_countdown: bool = True


@dataclass(frozen=True)
class EngineEvent:
    """Lightweight event emitted when engine state changes."""

    name: str
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class EngineSnapshot:
    """Pollable view of engine state for UI layers."""

    state: GameState
    round_id: UUID | None
    round_number: int
    total_rounds: int
    target_expression: ExpressionLabel | None
    validation_armed: bool
    incorrect_feedback: bool
    countdown_remaining: float | None
    remaining_seconds: float | None
    session: GameSession | None
    player: Player | None
    round_results: list[RoundResult]
    last_detection: DetectionResult | None
    game_over: bool


class GameEngineListener(Protocol):
    def on_engine_event(self, event: EngineEvent) -> None: ...


class GameEngine:
    """Owns transitions, scoring, timers, and round completion."""

    def __init__(
        self,
        difficulty: DifficultyConfig,
        *,
        scoring: ScoringSystem | None = None,
        enabled_expressions: Sequence[ExpressionLabel] | None = None,
        engine_config: GameEngineConfig | None = None,
        settings: object | None = None,
        clock: Clock | None = None,
        capture_manager: object | None = None,
        listener: GameEngineListener | None = None,
    ) -> None:
        self._clock = clock or time.monotonic
        self._listener = listener
        self._capture = capture_manager
        self._cfg = engine_config or GameEngineConfig()
        if settings is not None:
            self._cfg = _config_from_settings(settings, self._cfg, difficulty)

        self._difficulty = difficulty
        self._scoring = (
            scoring or ScoringSystem.from_settings(settings)
            if settings
            else (scoring or ScoringSystem())
        )
        expressions = tuple(enabled_expressions or _default_expressions(settings))
        self._challenge_gen = ChallengeGenerator(
            expressions,
            allow_consecutive_same_challenge=self._cfg.allow_consecutive_same_challenge,
            seed=self._cfg.challenge_seed,
        )

        self._state = GameState.IDLE
        self._session: GameSession | None = None
        self._round_manager: RoundManager | None = None
        self._timer: RoundTimer | None = None
        self._round_id: UUID | None = None
        self._round_started_at: float | None = None
        self._round_results: list[RoundResult] = []
        self._success_times: list[float] = []

        self._validation_armed = False
        self._correct_latched = False
        self._incorrect_feedback = False
        self._last_validation = ValidationStatus.IDLE
        self._last_detection: DetectionResult | None = None
        self._neutral_hold_started: float | None = None

        self._countdown_remaining: float | None = None
        self._countdown_resume_timer = False
        self._transition_deadline: float | None = None

        self._pending_events: list[EngineEvent] = []

    @property
    def state(self) -> GameState:
        return self._state

    @property
    def round_id(self) -> UUID | None:
        return self._round_id

    @property
    def round_results(self) -> list[RoundResult]:
        return list(self._round_results)

    @property
    def success_times(self) -> list[float]:
        return list(self._success_times)

    @property
    def scoring(self) -> ScoringSystem:
        return self._scoring

    def drain_events(self) -> list[EngineEvent]:
        events = list(self._pending_events)
        self._pending_events.clear()
        return events

    def snapshot(self) -> EngineSnapshot:
        remaining: float | None = None
        if self._timer is not None and self._state in {
            GameState.ROUND_ACTIVE,
            GameState.PAUSED,
        }:
            remaining = self._timer.remaining_seconds
        return EngineSnapshot(
            state=self._state,
            round_id=self._round_id,
            round_number=self._round_manager.current_round if self._round_manager else 0,
            total_rounds=self._difficulty.total_rounds,
            target_expression=(
                self._round_manager.current_challenge if self._round_manager else None
            ),
            validation_armed=self._validation_armed,
            incorrect_feedback=self._incorrect_feedback,
            countdown_remaining=self._countdown_remaining,
            remaining_seconds=remaining,
            session=self._session,
            player=self._session.player if self._session else None,
            round_results=list(self._round_results),
            last_detection=self._last_detection,
            game_over=self._state == GameState.GAME_OVER,
        )

    def start_setup(self) -> None:
        self._go(GameState.PLAYER_SETUP)

    def configure_session(
        self,
        player_name: str,
        difficulty: DifficultyConfig,
        capture_consent: bool,
    ) -> GameSession:
        if self._state not in {GameState.IDLE, GameState.PLAYER_SETUP, GameState.GAME_OVER}:
            raise RuntimeError("Cannot configure session in the current state")
        if self._state == GameState.IDLE:
            self._go(GameState.PLAYER_SETUP)

        normalized = validate_player_name(player_name)
        player = Player.create(normalized)
        session = GameSession.create(player, difficulty, consent=capture_consent)
        challenges = self._challenge_gen.generate(difficulty.total_rounds)
        self._difficulty = difficulty
        self._session = session
        self._round_manager = RoundManager(challenges)
        self._round_results.clear()
        self._success_times.clear()
        self._scoring = ScoringSystem(
            correct_score=self._scoring.correct_score,
            incorrect_score=self._scoring.incorrect_score,
            timeout_score=self._scoring.timeout_score,
            enable_speed_bonus=self._scoring.enable_speed_bonus,
            max_speed_bonus=self._scoring.max_speed_bonus,
            enable_streak_bonus=self._scoring.enable_streak_bonus,
            streak_bonus_interval=self._scoring.streak_bonus_interval,
            streak_bonus_points=self._scoring.streak_bonus_points,
        )

        if self._capture is not None and hasattr(self._capture, "set_consent"):
            self._capture.set_consent(capture_consent)
            if hasattr(self._capture, "session_id"):
                self._capture.session_id = session.session_id

        self._emit("session_configured", session_id=str(session.session_id))
        return session

    def begin_camera_check(self) -> None:
        self._go(GameState.CAMERA_CHECK)

    def mark_camera_ready(self) -> None:
        self._go(GameState.READY)

    def start_countdown(self) -> None:
        self._countdown_resume_timer = False
        self._countdown_remaining = self._cfg.countdown_seconds
        self._go(GameState.COUNTDOWN)

    def tick_countdown(self, now: float | None = None) -> None:
        if self._state != GameState.COUNTDOWN or self._countdown_remaining is None:
            return
        current = now if now is not None else self._clock()
        # Countdown is driven by explicit tick deltas from the caller via advance helpers.
        _ = current

    def advance_countdown(self, delta_seconds: float) -> None:
        if self._state != GameState.COUNTDOWN or self._countdown_remaining is None:
            return
        self._countdown_remaining = max(0.0, self._countdown_remaining - delta_seconds)
        if self._countdown_remaining <= 0:
            self._countdown_remaining = None
            self.start_round(resume_timer=self._countdown_resume_timer)

    def start_round(self, *, resume_timer: bool = False) -> None:
        if self._round_manager is None or self._session is None:
            raise RuntimeError("Session is not configured")

        self._round_id = uuid4()
        self._correct_latched = False
        self._incorrect_feedback = False
        self._last_validation = ValidationStatus.IDLE
        self._neutral_hold_started = None
        self._validation_armed = not self._cfg.require_neutral_reset

        if self._timer is None:
            self._timer = RoundTimer(
                self._difficulty.round_duration_seconds,
                clock=self._clock,
            )
        else:
            self._timer.reset(self._difficulty.round_duration_seconds)

        if resume_timer and self._timer.is_paused:
            self._timer.resume()
        elif not resume_timer:
            self._timer.start()
            self._round_started_at = self._clock()
        else:
            self._timer.resume()

        if self._capture is not None and hasattr(self._capture, "begin_round"):
            self._capture.begin_round(
                self._round_manager.current_round,
                self._round_manager.current_challenge,
            )

        self._go(GameState.ROUND_ACTIVE)
        round_no = self._round_manager.current_round if self._round_manager else 0
        logger.info(
            "[ROUND] Round %s started id=%s duration=%.2fs",
            round_no,
            self._round_id,
            self._difficulty.round_duration_seconds,
        )
        self._emit("round_started", round_id=str(self._round_id))

    def on_detection(
        self,
        result: DetectionResult,
        now: float | None = None,
        clean_frame: np.ndarray | None = None,
    ) -> None:
        current = now if now is not None else self._clock()
        self._last_detection = result

        if self._state != GameState.ROUND_ACTIVE or self._correct_latched:
            return
        if self._round_id is None:
            return

        debug_rid = result.debug.get("round_id")
        if debug_rid is not None and str(debug_rid) != str(self._round_id):
            return

        if self._capture is not None and hasattr(self._capture, "observe_detection"):
            self._capture.observe_detection(result, clean_frame)

        self._last_validation = result.validation_status
        self._incorrect_feedback = False

        if not self._validation_armed:
            self._update_neutral_reset(result, current)
            return

        if result.validation_status == ValidationStatus.CORRECT:
            self._complete_success(result, current, clean_frame)
            return

        if result.validation_status == ValidationStatus.INCORRECT:
            self._incorrect_feedback = True
            # Still honor an already-expired (or just-expired) deadline.
            self._finalize_timeout_if_due(current)
            return

        # Camera frames must not swallow the one-shot timeout without finalizing.
        self._finalize_timeout_if_due(current)

    def poll_round(self, now: float | None = None) -> bool:
        """Poll the active round timer; returns True when a timeout was finalized."""
        if self._state != GameState.ROUND_ACTIVE or self._timer is None or self._correct_latched:
            return False
        current = now if now is not None else self._clock()
        return self._finalize_timeout_if_due(current)

    def watchdog_tick(self, now: float | None = None) -> bool:
        """Recover stuck ROUND_ACTIVE when remaining time is already <= 0."""
        if self._state != GameState.ROUND_ACTIVE or self._timer is None or self._correct_latched:
            return False
        current = now if now is not None else self._clock()
        remaining = self._timer.remaining_seconds
        if remaining > 0 and not self._timer.timed_out:
            return False
        logger.warning(
            "[TIMER] Watchdog finalizing expired round round=%s remaining=%.3f timed_out=%s",
            self._round_manager.current_round if self._round_manager else "?",
            remaining,
            self._timer.timed_out,
        )
        return self._finalize_timeout_if_due(current)

    def _finalize_timeout_if_due(self, now: float) -> bool:
        """Idempotent timeout finalization for camera path, UI tick, and watchdog."""
        if self._state != GameState.ROUND_ACTIVE or self._timer is None or self._correct_latched:
            return False
        timed_out = self._timer.poll(now=now)
        # Defensive: remaining already 0 but one-shot True was consumed earlier.
        if not timed_out and self._timer.timed_out and not self._correct_latched:
            timed_out = True
        if timed_out:
            self._complete_timeout(now)
            return True
        return False

    def pause(self) -> None:
        if self._state != GameState.ROUND_ACTIVE:
            return
        if self._timer is not None:
            self._timer.pause()
        self._go(GameState.PAUSED)
        self._emit("paused")

    def resume(self) -> None:
        if self._state != GameState.PAUSED:
            return
        if not self._cfg.enable_countdown_every_round:
            if self._timer is not None:
                self._timer.resume()
            self._go(GameState.ROUND_ACTIVE)
            self._emit("resumed")
            return
        self._countdown_resume_timer = True
        self._countdown_remaining = self._cfg.countdown_seconds
        self._go(GameState.COUNTDOWN)
        self._emit("resume_countdown")

    def advance_after_transition(self, now: float | None = None) -> None:
        current = now if now is not None else self._clock()
        if self._state in {GameState.ROUND_SUCCESS, GameState.ROUND_FAILED}:
            if self._transition_deadline is None:
                self._arm_feedback_hold(now=current)
                return
            if current < self._transition_deadline:
                return
            self._transition_deadline = None
            self._enter_round_transition()
            self._transition_deadline = current + self._cfg.round_transition_seconds
            return
        if self._state != GameState.ROUND_TRANSITION:
            return
        if self._transition_deadline is None:
            self._transition_deadline = current + self._cfg.round_transition_seconds
            return
        if current < self._transition_deadline:
            return
        self._transition_deadline = None
        if self._round_manager is not None and self._round_manager.advance():
            if self._cfg.enable_countdown_every_round:
                self.start_countdown()
            else:
                self.start_round()
        else:
            self._go(GameState.GAME_OVER)
            self._emit("game_over")

    def restart(self) -> None:
        if self._session is None or self._round_manager is None:
            self.start_setup()
            return
        challenges = self._challenge_gen.generate(self._difficulty.total_rounds)
        self._round_manager = RoundManager(challenges)
        self._round_results.clear()
        self._success_times.clear()
        self._scoring.reset_streak()
        self._scoring.longest_streak = 0
        player = self._session.player
        player.total_score = 0
        player.correct_reactions = 0
        player.incorrect_reactions = 0
        player.timeouts = 0
        player.current_streak = 0
        player.longest_streak = 0
        player.total_reaction_time = 0.0
        player.average_reaction_time = None
        self._timer = None
        self._transition_deadline = None
        self._go(GameState.READY)
        self._emit("restarted")

    def return_to_menu(self) -> None:
        if self._state == GameState.GAME_OVER:
            self._go(GameState.PLAYER_SETUP)
        else:
            self._go(GameState.IDLE)
        self._emit("menu")

    def abort_error(self, reason: str = "unknown") -> None:
        if self._timer is not None:
            self._timer.cancel()
        self._go(GameState.ERROR)
        self._emit("error", reason=reason)

    def _complete_success(
        self,
        result: DetectionResult,
        now: float,
        clean_frame: np.ndarray | None,
    ) -> None:
        if self._correct_latched or self._round_manager is None or self._session is None:
            return
        self._correct_latched = True

        remaining = self._timer.remaining_seconds if self._timer else 0.0
        reaction = None
        if self._round_started_at is not None:
            reaction = now - self._round_started_at

        breakdown = self._scoring.score_round(
            RoundResultStatus.CORRECT,
            remaining_seconds=remaining,
            total_seconds=self._difficulty.round_duration_seconds,
        )
        self._apply_player_success(breakdown, reaction)

        capture_path = None
        if self._capture is not None and hasattr(self._capture, "capture_success"):
            capture_path = self._capture.capture_success(
                self._round_manager.current_round,
                self._round_manager.current_challenge,
                clean_frame=clean_frame,
                bounding_box=result.bounding_box,
                match_score=result.match_score,
            )

        round_result = self._build_round_result(
            result,
            status=RoundResultStatus.CORRECT,
            failure=FailureReason.NONE,
            breakdown=breakdown,
            reaction_time=reaction,
            remaining=remaining,
            capture_path=capture_path,
        )
        self._round_results.append(round_result)
        if reaction is not None:
            self._success_times.append(reaction)

        self._go(GameState.ROUND_SUCCESS)
        self._arm_feedback_hold()
        self._emit("round_success", round_id=str(self._round_id))

    def _complete_timeout(self, now: float) -> None:
        if self._correct_latched or self._round_manager is None or self._session is None:
            return
        self._correct_latched = True
        failure = _VALIDATION_TO_FAILURE.get(self._last_validation, FailureReason.UNKNOWN)
        breakdown = self._scoring.score_round(
            RoundResultStatus.TIMEOUT,
            total_seconds=self._difficulty.round_duration_seconds,
        )
        self._session.player.timeouts += 1
        if failure == FailureReason.INCORRECT_EXPRESSION:
            self._session.player.incorrect_reactions += 1

        capture_path = None
        if self._capture is not None and hasattr(self._capture, "capture_timeout"):
            capture_path = self._capture.capture_timeout(
                self._round_manager.current_round,
                self._round_manager.current_challenge,
            )

        round_result = self._build_round_result(
            self._last_detection or DetectionResult.empty(timestamp=now),
            status=RoundResultStatus.TIMEOUT,
            failure=failure,
            breakdown=breakdown,
            reaction_time=None,
            remaining=0.0,
            capture_path=capture_path,
        )
        self._round_results.append(round_result)

        self._go(GameState.ROUND_FAILED)
        self._arm_feedback_hold()
        round_no = self._round_manager.current_round if self._round_manager else 0
        logger.info(
            "[ROUND] Round %s finalization committed reason=timeout failure=%s",
            round_no,
            failure.value,
        )
        self._emit("round_timeout", failure_reason=failure.value)

    def _capture_moment_records(self) -> tuple[Any, ...]:
        if self._capture is not None and hasattr(self._capture, "round_moment_records"):
            return self._capture.round_moment_records()
        return ()

    def _build_round_result(
        self,
        result: DetectionResult,
        *,
        status: RoundResultStatus,
        failure: FailureReason,
        breakdown: RoundScoreBreakdown,
        reaction_time: float | None,
        remaining: float | None,
        capture_path: Any,
    ) -> RoundResult:
        assert self._session is not None
        assert self._round_manager is not None
        assert self._round_id is not None
        player = self._session.player
        player.total_score += breakdown.total_score

        return RoundResult(
            round_id=self._round_id,
            round_number=self._round_manager.current_round,
            session_id=self._session.session_id,
            player_id=player.player_id,
            target_expression=self._round_manager.current_challenge,
            detected_expression=result.detected_expression,
            expression_match_score=result.match_score,
            is_correct=status == RoundResultStatus.CORRECT,
            result_status=status,
            failure_reason=failure,
            reaction_time_seconds=reaction_time,
            round_duration_seconds=self._difficulty.round_duration_seconds,
            remaining_time_seconds=remaining,
            base_score=breakdown.base_score,
            speed_bonus=breakdown.speed_bonus,
            streak_bonus=breakdown.streak_bonus,
            total_score=breakdown.total_score,
            capture_path=capture_path,
            capture_timestamp=datetime.now(UTC) if capture_path else None,
            capture_moments=self._capture_moment_records(),
            completed_at=datetime.now(UTC),
        )

    def _apply_player_success(self, breakdown: RoundScoreBreakdown, reaction: float | None) -> None:
        assert self._session is not None
        player = self._session.player
        player.correct_reactions += 1
        player.current_streak = self._scoring.current_streak
        player.longest_streak = max(player.longest_streak, self._scoring.longest_streak)
        if reaction is not None:
            player.total_reaction_time += reaction
            player.average_reaction_time = player.total_reaction_time / player.correct_reactions

    def _update_neutral_reset(self, result: DetectionResult, now: float) -> None:
        neutral = result.detected_expression == ExpressionLabel.NEUTRAL
        low_target = result.match_score < self._cfg.neutral_target_score_max
        if not neutral and not low_target:
            self._neutral_hold_started = None
            return
        if self._neutral_hold_started is None:
            self._neutral_hold_started = now
            return
        held_ms = (now - self._neutral_hold_started) * 1000.0
        if held_ms >= self._cfg.neutral_reset_hold_ms:
            self._validation_armed = True
            self._neutral_hold_started = None
            self._emit("validation_armed")

    def _arm_feedback_hold(self, *, now: float | None = None) -> None:
        current = now if now is not None else self._clock()
        hold = max(0.0, float(self._cfg.round_feedback_seconds))
        self._transition_deadline = current + hold

    def _enter_round_transition(self) -> None:
        self._go(GameState.ROUND_TRANSITION)

    def _go(self, target: GameState) -> None:
        assert_transition(self._state, target)
        previous = self._state
        self._state = target
        self._emit("state_changed", from_state=previous.value, to_state=target.value)

    def _emit(self, name: str, **data: Any) -> None:
        event = EngineEvent(name, dict(data))
        self._pending_events.append(event)
        if self._listener is not None:
            self._listener.on_engine_event(event)


def _default_expressions(settings: object | None) -> tuple[ExpressionLabel, ...]:
    if settings is None:
        return (
            ExpressionLabel.SMILE,
            ExpressionLabel.SAD,
            ExpressionLabel.SCREAM,
            ExpressionLabel.ANGRY,
        )
    expr = getattr(settings, "enabled_expressions", None)
    if expr:
        return tuple(expr)
    return (
        ExpressionLabel.SMILE,
        ExpressionLabel.SAD,
        ExpressionLabel.SCREAM,
        ExpressionLabel.ANGRY,
    )


def _config_from_settings(
    settings: object,
    base: GameEngineConfig,
    difficulty: DifficultyConfig,
) -> GameEngineConfig:
    from src.game.rhythm_mode import round_transition_ms_for_level

    transition_ms = round_transition_ms_for_level(settings, difficulty.level)  # type: ignore[arg-type]
    require_reset = bool(getattr(settings, "require_neutral_reset", base.require_neutral_reset))
    between_rounds = bool(
        getattr(settings, "enable_neutral_reset_between_rounds", require_reset)
    )
    return GameEngineConfig(
        countdown_seconds=float(getattr(settings, "countdown_seconds", base.countdown_seconds)),
        round_transition_seconds=_ms_to_seconds(transition_ms, base.round_transition_seconds),
        require_neutral_reset=require_reset and between_rounds,
        neutral_reset_hold_ms=int(
            getattr(settings, "neutral_reset_hold_ms", base.neutral_reset_hold_ms)
        ),
        neutral_target_score_max=float(
            getattr(settings, "neutral_target_score_max", base.neutral_target_score_max)
        ),
        challenge_seed=getattr(settings, "challenge_seed", base.challenge_seed),
        allow_consecutive_same_challenge=bool(
            getattr(
                settings,
                "allow_consecutive_same_challenge",
                base.allow_consecutive_same_challenge,
            )
        ),
        enable_countdown_every_round=bool(
            getattr(settings, "enable_countdown_every_round", base.enable_countdown_every_round)
        ),
        enable_pre_round_countdown=bool(
            getattr(settings, "enable_pre_round_countdown", base.enable_pre_round_countdown)
        ),
    )


def _ms_to_seconds(value: object | None, default_seconds: float) -> float:
    if value is None:
        return default_seconds
    try:
        return float(value) / 1000.0
    except (TypeError, ValueError):
        return default_seconds
