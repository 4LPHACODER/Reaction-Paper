"""Hold clock must survive repeated identical set_validation_params calls."""

from __future__ import annotations

from src.ai.gesture_validator import GestureValidator
from src.ai.target_expression_validator import TargetExpressionValidator
from src.core.enums import ExpressionLabel, ValidationStatus


def test_gesture_validator_hold_survives_identical_param_updates() -> None:
    """Mirrors CameraWorker.set_validation_params no-op behavior."""
    validator = GestureValidator(match_threshold=0.5, hold_ms=200)
    validator.set_target(ExpressionLabel.SMILE)

    t0 = 1000.0
    first = validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.9,
        face_detected=True,
        now=t0,
    )
    assert first.status == ValidationStatus.HOLDING

    # Simulate game tick calling set_validation_params with same values.
    same_threshold = 0.5
    same_hold = 200
    if (
        float(validator.match_threshold) != same_threshold
        or int(validator.hold_ms) != same_hold
    ):
        validator.match_threshold = same_threshold
        validator.hold_ms = same_hold
        validator.reset_hold()

    mid = validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.9,
        face_detected=True,
        now=t0 + 0.05,
    )
    assert mid.status == ValidationStatus.HOLDING
    assert mid.hold_duration_ms >= 40.0

    done = validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.9,
        face_detected=True,
        now=t0 + 0.25,
    )
    assert done.status == ValidationStatus.CORRECT


def test_target_aware_hold_survives_legacy_threshold_noop() -> None:
    validator = TargetExpressionValidator(
        expression_match_thresholds={
            ExpressionLabel.SMILE: 0.45,
            ExpressionLabel.SAD: 0.38,
            ExpressionLabel.SCREAM: 0.55,
            ExpressionLabel.ANGRY: 0.40,
        },
        hold_ms=150,
        legacy_match_threshold=0.9,
    )
    validator.set_target(ExpressionLabel.SMILE)
    t0 = 50.0
    validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.7,
        face_detected=True,
        now=t0,
        target_score=0.7,
        expression_scores={"smile": 0.7, "sad": 0.1, "scream": 0.05, "angry": 0.05},
    )
    # No-op legacy threshold write must not clear hold.
    prev = validator.legacy_match_threshold
    if prev != 0.9:
        validator.legacy_match_threshold = 0.9
        validator.reset_hold()
    later = validator.validate(
        detected=ExpressionLabel.SMILE,
        match_score=0.7,
        face_detected=True,
        now=t0 + 0.2,
        target_score=0.7,
        expression_scores={"smile": 0.7, "sad": 0.1, "scream": 0.05, "angry": 0.05},
    )
    assert later.status == ValidationStatus.CORRECT
