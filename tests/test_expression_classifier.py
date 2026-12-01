"""Unit tests for heuristic expression classification."""

from __future__ import annotations

from src.ai.expression_classifier import ExpressionClassifier
from src.ai.expression_features import blendshapes_to_dict, weighted_score
from src.core.constants import EXPRESSION_WEIGHTS
from src.core.enums import ExpressionLabel


def _thresholds() -> dict[ExpressionLabel, float]:
    return {
        ExpressionLabel.SMILE: 0.60,
        ExpressionLabel.SAD: 0.35,
        ExpressionLabel.SCREAM: 0.65,
        ExpressionLabel.ANGRY: 0.55,
    }


def _classifier(*, window: int = 1) -> ExpressionClassifier:
    return ExpressionClassifier(_thresholds(), smoothing_window=window)


def test_smile_classification() -> None:
    blendshapes = {
        "mouthSmileLeft": 0.9,
        "mouthSmileRight": 0.9,
        "cheekSquintLeft": 0.5,
        "cheekSquintRight": 0.5,
    }
    result = _classifier().classify(blendshapes, apply_smoothing=False)
    assert result.label == ExpressionLabel.SMILE
    assert result.scores["smile"] >= 0.60


def test_sad_classification() -> None:
    blendshapes = {
        "mouthFrownLeft": 0.8,
        "mouthFrownRight": 0.8,
        "browInnerUp": 0.7,
    }
    result = _classifier().classify(blendshapes, apply_smoothing=False)
    assert result.label == ExpressionLabel.SAD


def test_sad_classification_near_threshold() -> None:
    """Moderate frown should classify as SAD after Phase 5 weight calibration."""
    blendshapes = {
        "mouthFrownLeft": 0.45,
        "mouthFrownRight": 0.45,
        "browInnerUp": 0.40,
        "mouthLowerDownLeft": 0.30,
        "mouthLowerDownRight": 0.30,
    }
    result = _classifier().classify(blendshapes, apply_smoothing=False)
    assert result.label == ExpressionLabel.SAD
    assert result.scores["sad"] >= 0.35


def test_scream_classification() -> None:
    blendshapes = {
        "jawOpen": 0.95,
        "mouthStretchLeft": 0.6,
        "mouthStretchRight": 0.6,
        "eyeWideLeft": 0.5,
        "eyeWideRight": 0.5,
    }
    result = _classifier().classify(blendshapes, apply_smoothing=False)
    assert result.label == ExpressionLabel.SCREAM


def test_angry_classification() -> None:
    blendshapes = {
        "browDownLeft": 0.9,
        "browDownRight": 0.9,
        "eyeSquintLeft": 0.7,
        "eyeSquintRight": 0.7,
        "mouthPressLeft": 0.6,
        "mouthPressRight": 0.6,
    }
    result = _classifier().classify(blendshapes, apply_smoothing=False)
    assert result.label == ExpressionLabel.ANGRY


def test_neutral_classification() -> None:
    blendshapes = {
        "mouthSmileLeft": 0.05,
        "mouthSmileRight": 0.05,
        "jawOpen": 0.02,
    }
    result = _classifier().classify(blendshapes, apply_smoothing=False)
    assert result.label == ExpressionLabel.NEUTRAL


def test_unknown_for_missing_blendshapes() -> None:
    result = _classifier().classify({}, apply_smoothing=False)
    assert result.label == ExpressionLabel.UNKNOWN
    assert result.is_ambiguous is True


def test_no_face_and_multiple_faces() -> None:
    classifier = _classifier()
    assert classifier.classify({"jawOpen": 0.9}, face_count=0).label == ExpressionLabel.NO_FACE
    assert (
        classifier.classify({"jawOpen": 0.9}, face_count=2).label == ExpressionLabel.MULTIPLE_FACES
    )


def test_multiple_faces_allowed_for_multiplayer() -> None:
    classifier = _classifier()
    blendshapes = {
        "mouthSmileLeft": 0.9,
        "mouthSmileRight": 0.9,
        "cheekSquintLeft": 0.5,
        "cheekSquintRight": 0.5,
    }
    result = classifier.classify(
        blendshapes,
        face_count=2,
        allow_multiple_faces=True,
        apply_smoothing=False,
    )
    assert result.label == ExpressionLabel.SMILE


def test_ambiguous_expression_scores() -> None:
    classifier = ExpressionClassifier(
        {
            ExpressionLabel.SMILE: 0.40,
            ExpressionLabel.SAD: 0.40,
            ExpressionLabel.SCREAM: 0.90,
            ExpressionLabel.ANGRY: 0.90,
        },
        smoothing_window=1,
        ambiguity_margin=0.10,
    )
    # Smile ≈ 0.80, Sad ≈ 0.80 → within ambiguity margin.
    blendshapes = {
        "mouthSmileLeft": 1.0,
        "mouthSmileRight": 1.0,
        "cheekSquintLeft": 0.0,
        "cheekSquintRight": 0.0,
        "mouthFrownLeft": 1.0,
        "mouthFrownRight": 1.0,
        "browInnerUp": 1.0,
        "mouthLowerDownLeft": 0.0,
        "mouthLowerDownRight": 0.0,
    }
    result = classifier.classify(blendshapes, apply_smoothing=False)
    assert abs(result.scores["smile"] - result.scores["sad"]) <= 0.10
    assert result.label == ExpressionLabel.UNKNOWN
    assert result.is_ambiguous is True


def test_score_normalization_clamped() -> None:
    score = weighted_score(
        {"mouthSmileLeft": 2.0, "mouthSmileRight": 2.0},
        EXPRESSION_WEIGHTS[ExpressionLabel.SMILE],
    )
    assert 0.0 <= score <= 1.0


def test_temporal_smoothing() -> None:
    classifier = _classifier(window=3)
    weak = {
        "mouthSmileLeft": 0.2,
        "mouthSmileRight": 0.2,
        "cheekSquintLeft": 0.0,
        "cheekSquintRight": 0.0,
    }
    strong = {
        "mouthSmileLeft": 1.0,
        "mouthSmileRight": 1.0,
        "cheekSquintLeft": 1.0,
        "cheekSquintRight": 1.0,
    }
    first = classifier.classify(weak)
    second = classifier.classify(strong)
    third = classifier.classify(strong)
    assert first.scores["smile"] < second.scores["smile"] <= third.scores["smile"]


def test_nan_and_inf_blendshapes_ignored() -> None:
    import math

    blendshapes = {
        "mouthSmileLeft": 1.0,
        "mouthSmileRight": float("nan"),
        "cheekSquintLeft": 1.0,
        "cheekSquintRight": 1.0,
    }
    classifier = _classifier()
    scores = classifier.score_expressions(blendshapes)
    assert all(math.isfinite(v) for v in scores.values())
    assert scores["smile"] >= 0.60
    result = classifier.classify(blendshapes, apply_smoothing=False)
    assert result.label == ExpressionLabel.SMILE


def test_hysteresis_holds_below_enter_threshold() -> None:
    smile_blend = {
        "mouthSmileLeft": 0.9,
        "mouthSmileRight": 0.9,
        "cheekSquintLeft": 0.5,
        "cheekSquintRight": 0.5,
    }
    classifier = ExpressionClassifier(
        _thresholds(),
        smoothing_window=1,
        enable_hysteresis=True,
        hysteresis_exit_delta=0.05,
    )
    enter = classifier.classify(smile_blend, apply_smoothing=False)
    assert enter.label == ExpressionLabel.SMILE

    weaker = {
        "mouthSmileLeft": 0.68,
        "mouthSmileRight": 0.68,
        "cheekSquintLeft": 0.15,
        "cheekSquintRight": 0.15,
    }
    hold = classifier.classify(weaker, apply_smoothing=False)
    assert hold.label == ExpressionLabel.SMILE
    assert hold.scores["smile"] < _thresholds()[ExpressionLabel.SMILE]

    classifier.reset()
    baseline = classifier.classify(weaker, apply_smoothing=False)
    assert baseline.label == ExpressionLabel.NEUTRAL


def test_reset_clears_stable_label() -> None:
    classifier = ExpressionClassifier(
        _thresholds(),
        smoothing_window=1,
        enable_hysteresis=True,
    )
    blendshapes = {
        "mouthSmileLeft": 0.9,
        "mouthSmileRight": 0.9,
        "cheekSquintLeft": 0.5,
        "cheekSquintRight": 0.5,
    }
    classifier.classify(blendshapes, apply_smoothing=False)
    classifier.reset()
    weak = {
        "mouthSmileLeft": 0.58,
        "mouthSmileRight": 0.58,
        "cheekSquintLeft": 0.2,
        "cheekSquintRight": 0.2,
    }
    after_reset = classifier.classify(weak, apply_smoothing=False)
    assert after_reset.label == ExpressionLabel.NEUTRAL


def test_blendshapes_to_dict_from_objects() -> None:
    class Category:
        def __init__(self, name: str, score: float) -> None:
            self.category_name = name
            self.score = score

    mapped = blendshapes_to_dict(
        [Category("jawOpen", 0.5), {"category_name": "eyeWideLeft", "score": 0.2}]
    )
    assert mapped == {"jawOpen": 0.5, "eyeWideLeft": 0.2}
