"""Stress: many simulated sessions must always reach GAME_OVER (no freeze)."""

from __future__ import annotations

import pytest

from src.ai.detection_result import DetectionResult
from src.core.enums import (
    DifficultyLevel,
    ExpressionLabel,
    GameState,
    TrackingStatus,
    ValidationStatus,
)
from src.game.difficulty import DifficultyConfig
from src.game.game_engine import GameEngine, GameEngineConfig
from tests.conftest import FakeClock


def _holding(now: float, *, target: ExpressionLabel = ExpressionLabel.SMILE) -> DetectionResult:
    return DetectionResult(
        timestamp=now,
        face_detected=True,
        face_count=1,
        tracking_status=TrackingStatus.TRACKING,
        detected_expression=ExpressionLabel.ANGRY,
        target_expression=target,
        match_score=0.2,
        validation_status=ValidationStatus.HOLDING,
        hold_progress=0.1,
    )


def _no_face(now: float) -> DetectionResult:
    return DetectionResult(
        timestamp=now,
        face_detected=False,
        face_count=0,
        tracking_status=TrackingStatus.LOST,
        detected_expression=ExpressionLabel.NO_FACE,
        target_expression=ExpressionLabel.SMILE,
        match_score=0.0,
        validation_status=ValidationStatus.NO_FACE,
        hold_progress=0.0,
    )


def _run_session(*, rounds: int, duration: float, mode: str) -> GameEngine:
    clock = FakeClock()
    engine = GameEngine(
        DifficultyConfig(
            level=DifficultyLevel.HARD,
            total_rounds=rounds,
            round_duration_seconds=duration,
            match_threshold=0.55,
            expression_hold_ms=50,
        ),
        engine_config=GameEngineConfig(
            countdown_seconds=0.0,
            round_transition_seconds=0.0,
            round_feedback_seconds=0.0,
            require_neutral_reset=False,
            challenge_seed=3,
            enable_countdown_every_round=False,
        ),
        clock=clock,
    )
    engine.start_setup()
    engine.configure_session(
        "Stress",
        DifficultyConfig(
            level=DifficultyLevel.HARD,
            total_rounds=rounds,
            round_duration_seconds=duration,
            match_threshold=0.55,
            expression_hold_ms=50,
        ),
        False,
    )
    engine.begin_camera_check()
    engine.mark_camera_ready()
    engine.start_countdown()
    engine.advance_countdown(0.0)

    steps = 0
    while engine.state != GameState.GAME_OVER and steps < rounds * 40:
        steps += 1
        if engine.state == GameState.ROUND_ACTIVE:
            clock.advance(duration + 0.02)
            if mode == "holding":
                engine.on_detection(_holding(clock.now), now=clock.now)
            elif mode == "no_face":
                engine.on_detection(_no_face(clock.now), now=clock.now)
            elif mode == "miss_then_poll":
                # Swallow on camera, recover on UI poll / watchdog.
                engine.on_detection(_holding(clock.now), now=clock.now)
                if engine.state == GameState.ROUND_ACTIVE:
                    engine.watchdog_tick(now=clock.now)
            else:
                engine.poll_round(clock.now)
            if engine.state == GameState.ROUND_ACTIVE:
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
    return engine


@pytest.mark.parametrize("mode", ["holding", "no_face", "miss_then_poll", "poll_only"])
@pytest.mark.parametrize("rounds", [9, 12])
def test_stress_sessions_reach_game_over(mode: str, rounds: int) -> None:
    engine = _run_session(rounds=rounds, duration=0.15, mode=mode)
    assert engine.state == GameState.GAME_OVER
    assert len(engine.round_results) == rounds


def test_many_sessions_batch() -> None:
    for i in range(25):
        mode = ("holding", "no_face", "miss_then_poll", "poll_only")[i % 4]
        engine = _run_session(rounds=12, duration=0.1, mode=mode)
        assert engine.state == GameState.GAME_OVER, f"session {i} mode={mode}"
        assert len(engine.round_results) == 12
