"""Target-aware validation for baseline sad/smile profiles."""

from __future__ import annotations

from config.settings import Settings
from src.ai.expression_runtime import build_classifier, build_validator
from src.ai.hybrid_expression_classifier import HybridExpressionClassifier
from src.ai.target_expression_validator import TargetExpressionValidator
from src.core.enums import ExpressionLabel, ValidationStatus
from tests.test_hybrid_expression import (
    BROW_SAD,
    MILD_SCREAM,
    MODERATE_ANGRY,
    MODERATE_SCREAM,
    NEUTRAL,
    POUT_SAD,
    SMILE,
    STRONG_FROWN,
)


def _classify(blendshapes: dict[str, float]):
    settings = Settings()
    clf = build_classifier(settings)
    assert isinstance(clf, HybridExpressionClassifier)
    return clf.classify(blendshapes, apply_smoothing=False)


def _validate_sad(blendshapes: dict[str, float]):
    settings = Settings()
    validator = build_validator(settings)
    assert isinstance(validator, TargetExpressionValidator)
    validator.hold_ms = 0
    validator.set_target(ExpressionLabel.SAD)
    hybrid = _classify(blendshapes)
    target_score = hybrid.scores.get(ExpressionLabel.SAD.value, 0.0)
    return validator.validate(
        detected=hybrid.label,
        match_score=hybrid.match_score,
        target_score=target_score,
        expression_scores=hybrid.scores,
        face_detected=True,
        face_count=1,
        is_ambiguous=hybrid.is_ambiguous,
        sad_pattern=hybrid.sad_pattern,
        pattern_flags=hybrid.pattern_flags,
    )


def test_strong_frown_passes_sad_target_aware() -> None:
    outcome = _validate_sad(STRONG_FROWN)
    assert outcome.status == ValidationStatus.CORRECT


def test_brow_sad_passes_without_sad_label() -> None:
    hybrid = _classify(BROW_SAD)
    assert hybrid.label in {ExpressionLabel.SAD, ExpressionLabel.NEUTRAL, ExpressionLabel.UNKNOWN}
    outcome = _validate_sad(BROW_SAD)
    assert outcome.status == ValidationStatus.CORRECT


def test_pout_passes_sad_target_aware() -> None:
    assert _validate_sad(POUT_SAD).status == ValidationStatus.CORRECT


def test_neutral_rejects_sad() -> None:
    assert _validate_sad(NEUTRAL).status != ValidationStatus.CORRECT


def test_smile_passes_smile_target() -> None:
    settings = Settings()
    validator = build_validator(settings)
    assert isinstance(validator, TargetExpressionValidator)
    validator.hold_ms = 0
    validator.set_target(ExpressionLabel.SMILE)
    hybrid = _classify(SMILE)
    target_score = hybrid.scores[ExpressionLabel.SMILE.value]
    outcome = validator.validate(
        detected=hybrid.label,
        match_score=hybrid.match_score,
        target_score=target_score,
        expression_scores=hybrid.scores,
        face_detected=True,
        face_count=1,
        is_ambiguous=hybrid.is_ambiguous,
    )
    assert outcome.status == ValidationStatus.CORRECT


def _validate_target(blendshapes: dict[str, float], target: ExpressionLabel):
    settings = Settings()
    validator = build_validator(settings)
    assert isinstance(validator, TargetExpressionValidator)
    validator.hold_ms = 0
    validator.set_target(target)
    hybrid = _classify(blendshapes)
    target_score = hybrid.scores.get(target.value, 0.0)
    return validator.validate(
        detected=hybrid.label,
        match_score=hybrid.match_score,
        target_score=target_score,
        expression_scores=hybrid.scores,
        face_detected=True,
        face_count=1,
        is_ambiguous=hybrid.is_ambiguous,
        sad_pattern=hybrid.sad_pattern,
        pattern_flags=hybrid.pattern_flags,
    )


def test_moderate_angry_passes_angry_target() -> None:
    assert _validate_target(MODERATE_ANGRY, ExpressionLabel.ANGRY).status == ValidationStatus.CORRECT


def test_mild_scream_passes_scream_target() -> None:
    assert _validate_target(MILD_SCREAM, ExpressionLabel.SCREAM).status == ValidationStatus.CORRECT


def test_moderate_scream_passes_scream_target() -> None:
    assert (
        _validate_target(MODERATE_SCREAM, ExpressionLabel.SCREAM).status
        == ValidationStatus.CORRECT
    )