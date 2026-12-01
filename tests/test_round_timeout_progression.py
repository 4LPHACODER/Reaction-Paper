"""Regression: timeout must finalize even when camera poll consumes the one-shot."""

from __future__ import annotations

import pytest

from src.ai.detection_result import DetectionResult
from src.core.enums import (
    DifficultyLevel,
    ExpressionLabel,
    GameState,
    RoundResultStatus,
    TrackingStatus,
    ValidationStatus,
)
from src.game.difficulty import DifficultyConfig
from src.game.game_engine import GameEngine, GameEngineConfig
from tests.conftest import FakeClock


def _config(*, rounds: int, duration: float = 1.0) -> DifficultyConfig:
    return DifficultyConfig(
        level=DifficultyLevel.HARD,
        total_rounds=rounds,
        round_duration_seconds=duration,
        match_threshold=0.55,
        expression_hold_ms=100,
    )


def _engine(*, rounds: int, duration: float = 1.0) -> tuple[GameEngine, FakeClock]:
    clock = FakeClock()
    engine = GameEngine(
        _config(rounds=rounds, duration=duration),
        engine_config=GameEngineConfig(
            countdown_seconds=0.0,
            round_transition_seconds=0.0,
            round_feedback_seconds=0.0,
            require_neutral_reset=False,
            challenge_seed=7,
            enable_countdown_every_round=False,
        ),
        clock=clock,
    )
    return engine, clock


def _holding(now: float) -> DetectionResult:
    return DetectionResult(
        timestamp=now,
        face_detected=True,
        face_count=1,
        tracking_status=TrackingStatus.TRACKING,
        detected_expression=ExpressionLabel.ANGRY,
        target_expression=ExpressionLabel.ANGRY,
        match_score=0.4,
        validation_status=ValidationStatus.HOLDING,
        hold_progress=0.2,
    )


def _bootstrap(engine: GameEngine, clock: FakeClock, *, duration: float) -> None:
    rounds = engine._difficulty.total_rounds  # noqa: SLF001
    engine.start_setup()
    engine.configure_session(
        "Tester",
        _config(rounds=rounds, duration=duration),
        False,
    )
    engine.begin_camera_check()
    engine.mark_camera_ready()
    engine.start_countdown()
    engine.advance_countdown(0.0)
    assert engine.state == GameState.ROUND_ACTIVE


def _drive_timeouts_to_game_over(
    engine: GameEngine, clock: FakeClock, *, rounds: int, duration: float
) -> None:
    steps = 0
    while engine.state != GameState.GAME_OVER and steps < rounds * 20:
        steps += 1
        if engine.state == GameState.ROUND_ACTIVE:
            # Expire round, then swallow timeout on camera path (the freeze bug).
            clock.advance(duration + 0.01)
            engine.on_detection(_holding(clock.now), now=clock.now)
            # UI tick must still finalize if camera path failed to (defensive).
            engine.poll_round(clock.now)
        elif engine.state in {
            GameState.ROUND_SUCCESS,
            GameState.ROUND_FAILED,
            GameState.ROUND_TRANSITION,
        }:
            clock.advance(0.05)
            engine.advance_after_transition(clock.now)
        elif engine.state == GameState.COUNTDOWN:
            engine.advance_countdown(0.0)
        else:
            break
    assert engine.state == GameState.GAME_OVER
    assert len(engine.round_results) == rounds


def test_camera_holding_after_expiry_finalizes_round() -> None:
    """Primary freeze regression: HOLDING after deadline must not leave ROUND_ACTIVE @ 0.0."""
    duration = 1.0
    engine, clock = _engine(rounds=1, duration=duration)
    _bootstrap(engine, clock, duration=duration)
    clock.advance(duration + 0.05)
    # Camera path consumes one-shot poll — must finalize immediately.
    engine.on_detection(_holding(clock.now), now=clock.now)
    if engine.state == GameState.ROUND_ACTIVE:
        assert engine.poll_round(clock.now) is True
    assert engine.state in {GameState.ROUND_FAILED, GameState.ROUND_TRANSITION, GameState.GAME_OVER}
    assert engine.state != GameState.ROUND_ACTIVE
    assert len(engine.round_results) == 1
    assert engine.round_results[0].result_status == RoundResultStatus.TIMEOUT


def test_poll_round_recovers_if_timeout_already_flagged() -> None:
    duration = 0.5
    engine, clock = _engine(rounds=1, duration=duration)
    _bootstrap(engine, clock, duration=duration)
    clock.advance(duration + 0.1)
    # Manually mimic swallowed poll: fire timer once without complete.
    assert engine._timer is not None  # noqa: SLF001
    assert engine._timer.poll(now=clock.now) is True  # noqa: SLF001
    assert engine.state == GameState.ROUND_ACTIVE
    assert engine.poll_round(clock.now) is True
    assert engine.state in {GameState.ROUND_FAILED, GameState.ROUND_TRANSITION, GameState.GAME_OVER}


@pytest.mark.parametrize("rounds", [1, 4, 8, 9, 10, 12, 20])
def test_all_timeouts_complete_configured_rounds(rounds: int) -> None:
    duration = 0.2
    engine, clock = _engine(rounds=rounds, duration=duration)
    _bootstrap(engine, clock, duration=duration)
    _drive_timeouts_to_game_over(engine, clock, rounds=rounds, duration=duration)


def test_timeout_without_further_camera_frames() -> None:
    duration = 0.4
    engine, clock = _engine(rounds=1, duration=duration)
    _bootstrap(engine, clock, duration=duration)
    clock.advance(duration + 0.1)
    assert engine.poll_round(clock.now) is True
    assert engine.state in {GameState.ROUND_FAILED, GameState.ROUND_TRANSITION, GameState.GAME_OVER}
