"""Tests for authoritative multiplayer game engine."""

from __future__ import annotations

from uuid import UUID, uuid4

from src.ai.detection_result import BoundingBox
from src.core.enums import (
    DifficultyLevel,
    ExpressionLabel,
    RoundResultStatus,
    TrackingState,
    ValidationStatus,
)
from src.game.difficulty import DifficultyConfig
from src.multiplayer.multiplayer_game_config import (
    MultiplayerCompetitionMode,
    MultiplayerGameConfig,
)
from src.multiplayer.multiplayer_game_engine import MultiplayerGameEngine
from src.multiplayer.multiplayer_game_state import MultiplayerGameState
from src.multiplayer.player_detection_result import PlayerDetectionResult
from tests.conftest import FakeClock


def _config(*, rounds: int = 2, mode: MultiplayerCompetitionMode = MultiplayerCompetitionMode.RACE):
    difficulty = DifficultyConfig(
        level=DifficultyLevel.EASY,
        total_rounds=rounds,
        round_duration_seconds=5.0,
        match_threshold=0.65,
        expression_hold_ms=300,
    )
    return MultiplayerGameConfig.from_settings(
        None,
        mode=mode,
        difficulty=difficulty,
        countdown_seconds=1.0,
        round_transition_seconds=0.0,
        round_feedback_seconds=0.0,
        require_neutral_reset=False,
        challenge_seed=99,
        starting_lives=3,
    )


def _engine(
    *,
    rounds: int = 2,
    clock: FakeClock | None = None,
    mode: MultiplayerCompetitionMode = MultiplayerCompetitionMode.RACE,
) -> tuple[MultiplayerGameEngine, FakeClock]:
    clk = clock or FakeClock()
    engine = MultiplayerGameEngine(_config(rounds=rounds, mode=mode), clock=clk)
    return engine, clk


def _bootstrap(engine: MultiplayerGameEngine, clock: FakeClock) -> list[UUID]:
    engine.start_match_setup()
    engine.configure_match(["Alice", "Bob"])
    engine.start_countdown()
    engine.advance_countdown(1.0)
    return [c.player_id for c in engine.snapshot().competitors]


def _player_detection(
    *,
    player_id: UUID,
    round_id: UUID,
    target: ExpressionLabel,
    slot: int = 1,
    timestamp: float = 0.0,
) -> PlayerDetectionResult:
    return PlayerDetectionResult(
        session_id=uuid4(),
        player_id=player_id,
        player_name="Player",
        slot_number=slot,
        track_id=None,
        frame_id=1,
        timestamp=timestamp,
        face_detected=True,
        tracking_state=TrackingState.TRACKED,
        bounding_box=BoundingBox(0.2, 0.2, 0.8, 0.8),
        target_expression=target,
        detected_expression=target,
        match_score=0.95,
        validation_status=ValidationStatus.CORRECT,
        debug={"round_id": str(round_id)},
    )


def test_fastest_success_does_not_end_round() -> None:
    engine, clock = _engine(rounds=1)
    players = _bootstrap(engine, clock)
    rid = engine.round_id
    assert rid is not None
    target = engine.snapshot().target_expression
    assert target is not None
    engine.on_player_detection(
        _player_detection(player_id=players[0], round_id=rid, target=target, slot=1),
        now=clock.now,
    )
    assert engine.state == MultiplayerGameState.ROUND_ACTIVE
    engine.on_player_detection(
        _player_detection(player_id=players[1], round_id=rid, target=target, slot=2),
        now=clock.now,
    )
    engine.advance_after_transition(clock.now)
    engine.advance_after_transition(clock.now)
    assert engine.state == MultiplayerGameState.GAME_OVER
    assert len(engine.round_results) == 1
    assert len(engine.round_results[0].player_results) == 2


def test_duplicate_player_scoring_ignored() -> None:
    engine, clock = _engine(rounds=1)
    players = _bootstrap(engine, clock)
    rid = engine.round_id
    assert rid is not None
    target = engine.snapshot().target_expression
    assert target is not None
    engine.on_player_detection(
        _player_detection(player_id=players[0], round_id=rid, target=target),
        now=clock.now,
    )
    score_after_first = engine.snapshot().competitors[0].total_score
    engine.on_player_detection(
        _player_detection(player_id=players[0], round_id=rid, target=target),
        now=clock.now,
    )
    assert engine.snapshot().competitors[0].total_score == score_after_first


def test_survival_invalidated_round_keeps_lives() -> None:
    engine, clock = _engine(rounds=2, mode=MultiplayerCompetitionMode.SURVIVAL)
    _bootstrap(engine, clock)
    rid = engine.round_id
    assert rid is not None
    before = engine.snapshot().competitors[0].lives
    engine.invalidate_round(reason="ambiguity")
    engine.advance_after_transition(clock.now)
    assert engine.snapshot().competitors[0].lives == before


def test_timeout_finalizes_unlocked_players() -> None:
    engine, clock = _engine(rounds=1)
    _bootstrap(engine, clock)
    clock.advance(5.0)
    engine.poll_round(clock.now)
    engine.advance_after_transition(clock.now)
    rr = engine.round_results[-1]
    assert all(row.result_status == RoundResultStatus.TIMEOUT for row in rr.player_results)
