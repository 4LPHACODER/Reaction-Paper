"""Unit tests for expression gesture validation."""

from __future__ import annotations

from src.ai.gesture_validator import GestureValidator
from src.core.enums import ExpressionLabel, ValidationStatus


def test_correct_target_expression_after_hold() -> None:
    validator = GestureValidator(match_threshold=0.80, hold_ms=500)
    validator.set_target(ExpressionLabel.SMILE)
    holding = validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.91,
        face_detected=True,
        now=100.0,
    )
    assert holding.status == ValidationStatus.HOLDING
    done = validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.91,
        face_detected=True,
        now=100.6,
    )
    assert done.status == ValidationStatus.CORRECT
    assert done.hold_progress == 1.0
    assert done.is_stable is True


def test_incorrect_target_expression() -> None:
    validator = GestureValidator(match_threshold=0.80, hold_ms=500)
    validator.set_target(ExpressionLabel.SMILE)
    result = validator.validate(
        detected=ExpressionLabel.ANGRY,
        match_score=0.90,
        face_detected=True,
        now=1.0,
    )
    assert result.status == ValidationStatus.INCORRECT


def test_insufficient_match_score() -> None:
    validator = GestureValidator(match_threshold=0.80, hold_ms=500)
    validator.set_target(ExpressionLabel.SAD)
    result = validator.validate(
        detected=ExpressionLabel.SAD,
        match_score=0.50,
        face_detected=True,
        now=1.0,
    )
    assert result.status == ValidationStatus.INSUFFICIENT_SCORE


def test_required_hold_duration_progress() -> None:
    validator = GestureValidator(match_threshold=0.80, hold_ms=1000)
    validator.set_target(ExpressionLabel.SCREAM)
    mid = validator.validate(
        detected=ExpressionLabel.SCREAM,
        match_score=0.90,
        face_detected=True,
        now=10.0,
    )
    assert mid.status == ValidationStatus.HOLDING
    mid2 = validator.validate(
        detected=ExpressionLabel.SCREAM,
        match_score=0.90,
        face_detected=True,
        now=10.5,
    )
    assert 0.4 <= mid2.hold_progress <= 0.6


def test_interrupted_expression_hold() -> None:
    validator = GestureValidator(match_threshold=0.80, hold_ms=500)
    validator.set_target(ExpressionLabel.ANGRY)
    validator.validate(
        detected=ExpressionLabel.ANGRY,
        match_score=0.90,
        face_detected=True,
        now=1.0,
    )
    interrupted = validator.validate(
        detected=ExpressionLabel.NEUTRAL,
        match_score=0.90,
        face_detected=True,
        now=1.2,
    )
    assert interrupted.status == ValidationStatus.INCORRECT
    resumed = validator.validate(
        detected=ExpressionLabel.ANGRY,
        match_score=0.90,
        face_detected=True,
        now=1.3,
    )
    assert resumed.status == ValidationStatus.HOLDING
    assert resumed.hold_duration_ms < 100


def test_lost_face_tracking_resets() -> None:
    validator = GestureValidator(match_threshold=0.80, hold_ms=500)
    validator.set_target(ExpressionLabel.SMILE)
    validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.95,
        face_detected=True,
        now=5.0,
    )
    lost = validator.validate(
        detected=ExpressionLabel.NO_FACE,
        match_score=0.0,
        face_detected=False,
        now=5.2,
    )
    assert lost.status == ValidationStatus.NO_FACE
    assert lost.hold_duration_ms == 0.0


def test_validation_state_reset() -> None:
    validator = GestureValidator(match_threshold=0.80, hold_ms=500)
    validator.set_target(ExpressionLabel.SMILE)
    validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.95,
        face_detected=True,
        now=2.0,
    )
    validator.reset()
    idle = validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.95,
        face_detected=True,
        now=3.0,
    )
    assert idle.status == ValidationStatus.IDLE


def test_ambiguous_status() -> None:
    validator = GestureValidator(match_threshold=0.80, hold_ms=500)
    validator.set_target(ExpressionLabel.SMILE)
    result = validator.validate(
        detected=ExpressionLabel.UNKNOWN,
        match_score=0.90,
        face_detected=True,
        is_ambiguous=True,
        now=1.0,
    )
    assert result.status == ValidationStatus.AMBIGUOUS


def test_multiple_faces_allowed_skips_gate() -> None:
    validator = GestureValidator(match_threshold=0.80, hold_ms=500)
    validator.set_target(ExpressionLabel.SMILE)
    result = validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.90,
        face_detected=True,
        face_count=2,
        allow_multiple_faces=True,
        now=1.0,
    )
    assert result.status == ValidationStatus.HOLDING
