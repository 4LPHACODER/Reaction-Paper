"""Hybrid expression classifier — v1.1 synthetic profiles."""

from __future__ import annotations

import math

from config.settings import Settings
from src.ai.expression_features import weighted_score
from src.ai.expression_runtime import build_classifier
from src.ai.hybrid_expression_classifier import HybridExpressionClassifier
from src.core.constants import EXPRESSION_WEIGHTS
from src.core.enums import ExpressionLabel

STRONG_FROWN = {
    "mouthFrownLeft": 0.97,
    "mouthFrownRight": 0.97,
    "mouthSmileLeft": 0.02,
    "mouthSmileRight": 0.02,
}

BROW_SAD = {
    "browInnerUp": 0.85,
    "mouthFrownLeft": 0.08,
    "mouthFrownRight": 0.08,
    "mouthSmileLeft": 0.03,
    "mouthSmileRight": 0.03,
    "jawOpen": 0.02,
}

POUT_SAD = {
    "mouthPucker": 0.72,
    "mouthSmileLeft": 0.04,
    "mouthSmileRight": 0.05,
}

NEUTRAL = {
    "mouthSmileLeft": 0.05,
    "mouthSmileRight": 0.05,
    "mouthFrownLeft": 0.03,
    "mouthFrownRight": 0.04,
    "jawOpen": 0.02,
}

SMILE = {
    "mouthSmileLeft": 0.9,
    "mouthSmileRight": 0.9,
    "cheekSquintLeft": 0.5,
    "cheekSquintRight": 0.5,
}


def _hybrid() -> HybridExpressionClassifier:
    settings = Settings()
    clf = build_classifier(settings)
    assert isinstance(clf, HybridExpressionClassifier)
    return clf


def test_strong_frown_legacy_score_matches_baseline() -> None:
    legacy = weighted_score(STRONG_FROWN, EXPRESSION_WEIGHTS[ExpressionLabel.SAD])
    assert math.isclose(legacy, 0.544, abs_tol=0.02)


def test_strong_frown_hybrid_pattern_a() -> None:
    outcome = _hybrid().classify(STRONG_FROWN, apply_smoothing=False)
    assert outcome.sad_pattern == "A"
    assert outcome.scores["sad"] >= Settings().sad_threshold


def test_brow_sad_pattern_b() -> None:
    outcome = _hybrid().classify(BROW_SAD, apply_smoothing=False)
    assert outcome.sad_pattern == "B"
    assert outcome.scores["sad"] >= Settings().sad_threshold


def test_pout_pattern_c() -> None:
    outcome = _hybrid().classify(POUT_SAD, apply_smoothing=False)
    assert outcome.sad_pattern == "C"
    assert outcome.scores["sad"] >= Settings().sad_threshold


def test_neutral_stays_low_sad() -> None:
    outcome = _hybrid().classify(NEUTRAL, apply_smoothing=False)
    assert outcome.scores.get("sad", 0.0) < Settings().sad_threshold
    assert outcome.sad_pattern == "none"


def test_smile_still_classifies() -> None:
    outcome = _hybrid().classify(SMILE, apply_smoothing=False)
    assert outcome.label == ExpressionLabel.SMILE
    assert outcome.scores["smile"] >= Settings().smile_threshold


MODERATE_ANGRY = {
    "browDownLeft": 0.45,
    "browDownRight": 0.45,
    "mouthPressLeft": 0.35,
    "mouthPressRight": 0.35,
    "eyeSquintLeft": 0.30,
    "eyeSquintRight": 0.30,
    "mouthSmileLeft": 0.04,
    "mouthSmileRight": 0.04,
    "jawOpen": 0.05,
    "mouthFrownLeft": 0.12,
    "mouthFrownRight": 0.12,
}

MILD_SCREAM = {
    "jawOpen": 0.50,
    "mouthStretchLeft": 0.20,
    "mouthStretchRight": 0.20,
    "eyeWideLeft": 0.28,
    "eyeWideRight": 0.28,
    "mouthSmileLeft": 0.05,
    "mouthSmileRight": 0.05,
}

MODERATE_SCREAM = {
    "jawOpen": 0.65,
    "mouthStretchLeft": 0.30,
    "mouthStretchRight": 0.30,
    "eyeWideLeft": 0.40,
    "eyeWideRight": 0.40,
    "mouthSmileLeft": 0.04,
    "mouthSmileRight": 0.04,
}


def test_moderate_angry_clears_playable_threshold() -> None:
    outcome = _hybrid().classify(MODERATE_ANGRY, apply_smoothing=False)
    assert outcome.scores["angry"] >= Settings().angry_threshold
    assert Settings().angry_threshold <= 0.40
    assert any(
        outcome.pattern_flags.get(key)
        for key in ("angry_pattern_brow", "angry_pattern_press", "angry_pattern_tense")
    )


def test_mild_scream_clears_playable_threshold() -> None:
    outcome = _hybrid().classify(MILD_SCREAM, apply_smoothing=False)
    assert outcome.scores["scream"] >= Settings().scream_threshold
    assert Settings().scream_threshold <= 0.48
    assert any(
        outcome.pattern_flags.get(key)
        for key in ("scream_pattern_jaw", "scream_pattern_geom", "scream_pattern_eyes")
    )


def test_moderate_scream_classifies() -> None:
    outcome = _hybrid().classify(MODERATE_SCREAM, apply_smoothing=False)
    assert outcome.scores["scream"] >= Settings().scream_threshold
    assert outcome.label in {
        ExpressionLabel.SCREAM,
        ExpressionLabel.UNKNOWN,  # allowed if ambiguous with another qualify
    }