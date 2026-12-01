"""Tests for authoritative GameEngine FSM behavior."""

from __future__ import annotations

from uuid import uuid4

import numpy as np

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


def _easy_config(*, rounds: int = 2) -> DifficultyConfig:
    return DifficultyConfig(
        level=DifficultyLevel.EASY,
        total_rounds=rounds,
        round_duration_seconds=5.0,
        match_threshold=0.65,
        expression_hold_ms=300,
    )


def _engine(*, rounds: int = 2, clock: FakeClock | None = None) -> tuple[GameEngine, FakeClock]:
    clk = clock or FakeClock()
    engine = GameEngine(
        _easy_config(rounds=rounds),
        engine_config=GameEngineConfig(
            countdown_seconds=1.0,
            round_transition_seconds=0.0,
            require_neutral_reset=False,
            challenge_seed=42,
        ),
        clock=clk,
    )
    return engine, clk


def _correct_detection(
    *,
    round_id: str | None = None,
    timestamp: float = 0.0,
    target: ExpressionLabel = ExpressionLabel.SMILE,
) -> DetectionResult:
    from src.ai.detection_result import BoundingBox

    return DetectionResult(
        timestamp=timestamp,
        face_detected=True,
        face_count=1,
        tracking_status=TrackingStatus.TRACKING,
        bounding_box=BoundingBox(0.25, 0.25, 0.75, 0.75),
        detected_expression=target,
        target_expression=target,
        match_score=0.95,
        validation_status=ValidationStatus.CORRECT,
        debug={"round_id": round_id} if round_id is not None else {},
    )


def _bootstrap_to_active(engine: GameEngine, clock: FakeClock) -> None:
    engine.start_setup()
    engine.configure_session("Player", _easy_config(rounds=engine._difficulty.total_rounds), False)  # noqa: SLF001
    engine.begin_camera_check()
    engine.mark_camera_ready()
    engine.start_countdown()
    engine.advance_countdown(1.0)


def test_happy_path_transitions_to_round_active() -> None:
    engine, clock = _engine()
    _bootstrap_to_active(engine, clock)
    assert engine.state == GameState.ROUND_ACTIVE
    assert engine.round_id is not None


def test_duplicate_scoring_prevented() -> None:
    engine, clock = _engine(rounds=1)
    _bootstrap_to_active(engine, clock)
    rid = str(engine.round_id)
    engine.on_detection(_correct_detection(round_id=rid, timestamp=clock.now))
    assert engine.state in {GameState.ROUND_SUCCESS, GameState.ROUND_TRANSITION}
    score_after_first = engine.snapshot().player.total_score  # type: ignore[union-attr]

    engine.on_detection(_correct_detection(round_id=rid, timestamp=clock.now))
    assert engine.snapshot().player.total_score == score_after_first  # type: ignore[union-attr]
    assert len(engine.round_results) == 1


def test_stale_round_id_ignored() -> None:
    engine, clock = _engine(rounds=1)
    _bootstrap_to_active(engine, clock)
    stale = str(uuid4())
    engine.on_detection(_correct_detection(round_id=stale, timestamp=clock.now))
    assert engine.state == GameState.ROUND_ACTIVE
    assert len(engine.round_results) == 0


def test_pause_and_resume_via_countdown() -> None:
    clk = FakeClock()
    engine = GameEngine(
        _easy_config(),
        engine_config=GameEngineConfig(
            countdown_seconds=1.0,
            round_transition_seconds=0.0,
            require_neutral_reset=False,
            challenge_seed=42,
            enable_countdown_every_round=True,
        ),
        clock=clk,
    )
    clock = clk
    _bootstrap_to_active(engine, clock)
    engine.pause()
    assert engine.state == GameState.PAUSED

    engine.on_detection(_correct_detection(round_id=str(engine.round_id)))
    assert engine.state == GameState.PAUSED

    engine.resume()
    assert engine.state == GameState.COUNTDOWN
    engine.advance_countdown(1.0)
    assert engine.state == GameState.ROUND_ACTIVE


def test_timeout_maps_failure_reason() -> None:
    engine, clock = _engine(rounds=1)
    _bootstrap_to_active(engine, clock)
    wrong = DetectionResult(
        timestamp=clock.now,
        face_detected=True,
        face_count=1,
        tracking_status=TrackingStatus.TRACKING,
        detected_expression=ExpressionLabel.ANGRY,
        target_expression=ExpressionLabel.SMILE,
        match_score=0.2,
        validation_status=ValidationStatus.INCORRECT,
    )
    engine.on_detection(wrong, now=clock.now)
    clock.advance(5.0)
    engine.poll_round(clock.now)
    assert engine.state in {GameState.ROUND_FAILED, GameState.ROUND_TRANSITION}
    rr = engine.round_results[-1]
    assert rr.result_status == RoundResultStatus.TIMEOUT


def test_complete_all_rounds_reaches_game_over() -> None:
    engine, clock = _engine(rounds=2)
    _bootstrap_to_active(engine, clock)

    steps = 0
    while engine.state != GameState.GAME_OVER and steps < 40:
        steps += 1
        if engine.state == GameState.ROUND_ACTIVE:
            rid = str(engine.round_id)
            target = engine.snapshot().target_expression
            engine.on_detection(
                _correct_detection(
                    round_id=rid,
                    timestamp=clock.now,
                    target=target or ExpressionLabel.SMILE,
                )
            )
        elif engine.state in {
            GameState.ROUND_SUCCESS,
            GameState.ROUND_FAILED,
            GameState.ROUND_TRANSITION,
        }:
            clock.advance(0.6)
            engine.advance_after_transition(clock.now)
        elif engine.state == GameState.COUNTDOWN:
            engine.advance_countdown(1.0)

    assert engine.state == GameState.GAME_OVER
    assert len(engine.round_results) == 2


def test_restart_from_paused_reaches_ready_then_countdown() -> None:
    engine, clock = _engine(rounds=2)
    _bootstrap_to_active(engine, clock)
    engine.pause()
    assert engine.state == GameState.PAUSED
    engine.restart()
    assert engine.state == GameState.READY
    engine.start_countdown()
    assert engine.state == GameState.COUNTDOWN
    engine.advance_countdown(1.0)
    assert engine.state == GameState.ROUND_ACTIVE


def test_advance_after_success_starts_next_round() -> None:
    engine, clock = _engine(rounds=2)
    _bootstrap_to_active(engine, clock)
    rid = str(engine.round_id)
    target = engine.snapshot().target_expression or ExpressionLabel.SMILE
    engine.on_detection(_correct_detection(round_id=rid, timestamp=clock.now, target=target))
    assert engine.state == GameState.ROUND_SUCCESS
    clock.advance(0.6)
    engine.advance_after_transition(clock.now)
    assert engine.state == GameState.ROUND_TRANSITION
    clock.advance(0.1)
    engine.advance_after_transition(clock.now)
    assert engine.state == GameState.ROUND_ACTIVE
    assert engine.snapshot().round_number == 2


def test_countdown_every_round_from_transition() -> None:
    clk = FakeClock()
    engine = GameEngine(
        _easy_config(rounds=2),
        engine_config=GameEngineConfig(
            countdown_seconds=1.0,
            round_transition_seconds=0.0,
            round_feedback_seconds=0.0,
            require_neutral_reset=False,
            challenge_seed=42,
            enable_countdown_every_round=True,
        ),
        clock=clk,
    )
    _bootstrap_to_active(engine, clk)
    rid = str(engine.round_id)
    target = engine.snapshot().target_expression or ExpressionLabel.SMILE
    engine.on_detection(_correct_detection(round_id=rid, timestamp=clk.now, target=target))
    engine.advance_after_transition(clk.now)  # SUCCESS → TRANSITION
    engine.advance_after_transition(clk.now)  # TRANSITION → COUNTDOWN
    assert engine.state == GameState.COUNTDOWN


def test_mid_round_incorrect_only_sets_feedback() -> None:
    engine, clock = _engine()
    _bootstrap_to_active(engine, clock)
    snap_before = engine.snapshot()
    engine.on_detection(
        DetectionResult(
            timestamp=clock.now,
            face_detected=True,
            face_count=1,
            tracking_status=TrackingStatus.TRACKING,
            detected_expression=ExpressionLabel.ANGRY,
            target_expression=ExpressionLabel.SMILE,
            match_score=0.4,
            validation_status=ValidationStatus.INCORRECT,
        ),
        now=clock.now,
    )
    assert engine.state == GameState.ROUND_ACTIVE
    assert engine.snapshot().incorrect_feedback is True
    assert len(engine.round_results) == 0
    assert snap_before.remaining_seconds == engine.snapshot().remaining_seconds


def test_capture_hook_invoked_with_clean_frame(tmp_path) -> None:
    from src.capture.capture_manager import CaptureManager

    clock = FakeClock()
    session_id = uuid4()
    capture = CaptureManager(session_id=session_id, capture_root=tmp_path, consent=True)
    engine = GameEngine(
        _easy_config(rounds=1),
        engine_config=GameEngineConfig(require_neutral_reset=False, countdown_seconds=0.0),
        clock=clock,
        capture_manager=capture,
    )
    engine.start_setup()
    engine.configure_session("Cap", _easy_config(rounds=1), True)
    capture.set_consent(True)
    engine.begin_camera_check()
    engine.mark_camera_ready()
    engine.start_countdown()
    engine.advance_countdown(0.0)
    frame = np.zeros((48, 48, 3), dtype=np.uint8)
    det = _correct_detection(round_id=str(engine.round_id))
    engine.on_detection(det, clean_frame=frame)
    rr = engine.round_results[0]
    assert rr.capture_path is not None
