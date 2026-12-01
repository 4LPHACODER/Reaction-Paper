"""Hybrid blendshape + pattern + geometry expression classifier (v1.1)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from src.ai.expression_classifier import (
    ClassificationOutcome,
    ExpressionClassifier,
    _sanitize_blendshapes,
)
from src.ai.expression_features import get_feature, weighted_score
from src.ai.landmark_geometry import GeometryFeatures, extract_geometry_features
from src.core.constants import EXPRESSION_WEIGHTS, TARGET_EXPRESSIONS
from src.core.enums import ExpressionLabel


def _avg_pair(features: Mapping[str, float], left: str, right: str) -> float:
    return (get_feature(features, left) + get_feature(features, right)) * 0.5


def _apply_neutral_baseline(
    blendshapes: dict[str, float],
    baseline: Mapping[str, float] | None,
) -> dict[str, float]:
    if not baseline:
        return blendshapes
    adjusted: dict[str, float] = {}
    keys = set(blendshapes) | set(baseline)
    for key in keys:
        adjusted[key] = max(0.0, min(1.0, blendshapes.get(key, 0.0) - baseline.get(key, 0.0)))
    return adjusted


def _smile_avg(features: Mapping[str, float]) -> float:
    return _avg_pair(features, "mouthSmileLeft", "mouthSmileRight")


def _sad_pattern_strength(
    features: Mapping[str, float],
    *,
    mouth_frown_thr: float,
    inner_brow_thr: float,
    pout_thr: float,
    max_smile: float,
) -> tuple[str, float, dict[str, bool]]:
    smile = _smile_avg(features)
    jaw = get_feature(features, "jawOpen")
    frown = _avg_pair(features, "mouthFrownLeft", "mouthFrownRight")
    brow_up = get_feature(features, "browInnerUp")
    pout = max(
        get_feature(features, "mouthShrugLower"),
        get_feature(features, "mouthPucker"),
    )

    flags = {
        "sad_pattern_a_mouth": frown >= mouth_frown_thr and smile <= max_smile,
        "sad_pattern_b_brow": brow_up >= inner_brow_thr and smile <= max_smile and jaw <= 0.35,
        "sad_pattern_c_pout": pout >= pout_thr and smile <= max_smile,
    }

    strengths: list[tuple[str, float]] = []
    if flags["sad_pattern_a_mouth"]:
        strengths.append(("A", min(1.0, frown * 0.55 + (1.0 - smile) * 0.2)))
    if flags["sad_pattern_b_brow"]:
        strengths.append(("B", min(1.0, brow_up * 0.5 + frown * 0.15 + (1.0 - smile) * 0.15)))
    if flags["sad_pattern_c_pout"]:
        strengths.append(("C", min(1.0, pout * 0.5 + (1.0 - smile) * 0.15)))

    if not strengths:
        return "none", 0.0, flags
    best = max(strengths, key=lambda item: item[1])
    return best[0], best[1], flags


def _scream_pattern_strength(
    features: Mapping[str, float],
    geometry: GeometryFeatures,
    *,
    jaw_thr: float = 0.42,
    max_smile: float = 0.30,
) -> tuple[str, float, dict[str, bool]]:
    """Open-mouth / wide-eye pattern for playable scream detection."""
    smile = _smile_avg(features)
    jaw = get_feature(features, "jawOpen")
    eye_wide = _avg_pair(features, "eyeWideLeft", "eyeWideRight")
    mouth_open = geometry.mouth_open_ratio if geometry.available else 0.0

    flags = {
        "scream_pattern_jaw": jaw >= jaw_thr and smile <= max_smile,
        "scream_pattern_geom": mouth_open >= 0.28 and smile <= max_smile,
        "scream_pattern_eyes": eye_wide >= 0.35 and jaw >= 0.30 and smile <= max_smile,
    }
    strengths: list[tuple[str, float]] = []
    if flags["scream_pattern_jaw"]:
        strengths.append(("jaw", min(1.0, jaw * 0.7 + eye_wide * 0.15 + (1.0 - smile) * 0.1)))
    if flags["scream_pattern_geom"]:
        strengths.append(("geom", min(1.0, mouth_open * 0.65 + jaw * 0.2 + (1.0 - smile) * 0.1)))
    if flags["scream_pattern_eyes"]:
        strengths.append(("eyes", min(1.0, eye_wide * 0.45 + jaw * 0.4 + (1.0 - smile) * 0.1)))
    if not strengths:
        return "none", 0.0, flags
    best = max(strengths, key=lambda item: item[1])
    return best[0], best[1], flags


def _angry_pattern_strength(
    features: Mapping[str, float],
    *,
    brow_thr: float = 0.32,
    press_thr: float = 0.22,
    max_smile: float = 0.28,
) -> tuple[str, float, dict[str, bool]]:
    """Brows-down + pressed lips pattern for playable angry detection."""
    smile = _smile_avg(features)
    brow_down = _avg_pair(features, "browDownLeft", "browDownRight")
    mouth_press = _avg_pair(features, "mouthPressLeft", "mouthPressRight")
    squint = _avg_pair(features, "eyeSquintLeft", "eyeSquintRight")
    jaw = get_feature(features, "jawOpen")

    flags = {
        "angry_pattern_brow": brow_down >= brow_thr and smile <= max_smile and jaw <= 0.40,
        "angry_pattern_press": mouth_press >= press_thr and smile <= max_smile and jaw <= 0.35,
        "angry_pattern_tense": (
            brow_down >= 0.25 and (mouth_press >= 0.18 or squint >= 0.25) and smile <= max_smile
        ),
    }
    strengths: list[tuple[str, float]] = []
    if flags["angry_pattern_brow"]:
        strengths.append(
            ("brow", min(1.0, brow_down * 0.55 + mouth_press * 0.2 + squint * 0.15 + (1.0 - smile) * 0.1))
        )
    if flags["angry_pattern_press"]:
        strengths.append(
            ("press", min(1.0, mouth_press * 0.5 + brow_down * 0.25 + (1.0 - smile) * 0.15))
        )
    if flags["angry_pattern_tense"]:
        strengths.append(
            ("tense", min(1.0, brow_down * 0.4 + mouth_press * 0.25 + squint * 0.2 + (1.0 - smile) * 0.1))
        )
    if not strengths:
        return "none", 0.0, flags
    best = max(strengths, key=lambda item: item[1])
    return best[0], best[1], flags


def _enhanced_expression_scores(
    features: Mapping[str, float],
    geometry: GeometryFeatures,
) -> dict[str, float]:
    legacy: dict[str, float] = {}
    for label in TARGET_EXPRESSIONS:
        legacy[label.value] = weighted_score(features, EXPRESSION_WEIGHTS[label])

    smile = legacy[ExpressionLabel.SMILE.value]
    cheek = _avg_pair(features, "cheekSquintLeft", "cheekSquintRight")
    smile_boosted = max(smile, min(1.0, _smile_avg(features) * 0.35 + cheek * 0.25 + smile * 0.5))

    scream_legacy = legacy[ExpressionLabel.SCREAM.value]
    jaw = get_feature(features, "jawOpen")
    eye_wide = _avg_pair(features, "eyeWideLeft", "eyeWideRight")
    mouth_open = geometry.mouth_open_ratio if geometry.available else 0.0
    scream_boosted = max(
        scream_legacy,
        min(1.0, jaw * 0.55 + eye_wide * 0.15 + mouth_open * 0.20 + scream_legacy * 0.25),
        min(1.0, jaw * 0.70 + scream_legacy * 0.30),
    )

    angry_legacy = legacy[ExpressionLabel.ANGRY.value]
    brow_down = _avg_pair(features, "browDownLeft", "browDownRight")
    mouth_press = _avg_pair(features, "mouthPressLeft", "mouthPressRight")
    squint = _avg_pair(features, "eyeSquintLeft", "eyeSquintRight")
    angry_boosted = max(
        angry_legacy,
        min(
            1.0,
            brow_down * 0.40 + mouth_press * 0.25 + squint * 0.15 + angry_legacy * 0.35,
        ),
    )

    sad_legacy = legacy[ExpressionLabel.SAD.value]
    geom_boost = geometry.mouth_corner_drop * 0.25 if geometry.available else 0.0

    return {
        ExpressionLabel.SMILE.value: smile_boosted,
        ExpressionLabel.SAD.value: sad_legacy,
        ExpressionLabel.SCREAM.value: scream_boosted,
        ExpressionLabel.ANGRY.value: angry_boosted,
        "_sad_geom_boost": geom_boost,
    }


@dataclass(frozen=True)
class HybridClassificationOutcome:
    """Hybrid classifier output with diagnostic fields."""

    label: ExpressionLabel
    scores: dict[str, float]
    match_score: float
    is_ambiguous: bool
    sad_pattern: str
    pattern_flags: dict[str, bool]
    reject_hints: tuple[str, ...] = ()

    def as_classification_outcome(self) -> ClassificationOutcome:
        return ClassificationOutcome(
            label=self.label,
            scores={k: v for k, v in self.scores.items() if not k.startswith("_")},
            match_score=self.match_score,
            is_ambiguous=self.is_ambiguous,
        )


class HybridExpressionClassifier:
    """Blendshape heuristic enriched with sad patterns and optional geometry."""

    def __init__(
        self,
        thresholds: Mapping[ExpressionLabel, float],
        *,
        enabled_expressions: tuple[ExpressionLabel, ...] | None = None,
        smoothing_window: int = 5,
        ambiguity_margin: float = 0.08,
        enable_hysteresis: bool = False,
        hysteresis_exit_delta: float = 0.05,
        sad_mouth_frown_thr: float = 0.25,
        sad_inner_brow_thr: float = 0.30,
        sad_pout_thr: float = 0.35,
        sad_max_smile: float = 0.25,
        neutral_blendshape_baseline: Mapping[str, float] | None = None,
    ) -> None:
        self._base = ExpressionClassifier(
            thresholds,
            enabled_expressions=enabled_expressions,
            smoothing_window=smoothing_window,
            ambiguity_margin=ambiguity_margin,
            enable_hysteresis=enable_hysteresis,
            hysteresis_exit_delta=hysteresis_exit_delta,
        )
        self.sad_mouth_frown_thr = sad_mouth_frown_thr
        self.sad_inner_brow_thr = sad_inner_brow_thr
        self.sad_pout_thr = sad_pout_thr
        self.sad_max_smile = sad_max_smile
        self._neutral_baseline = dict(neutral_blendshape_baseline or {})

    @property
    def thresholds(self) -> dict[ExpressionLabel, float]:
        return self._base.thresholds

    @thresholds.setter
    def thresholds(self, value: Mapping[ExpressionLabel, float]) -> None:
        self._base.thresholds = dict(value)

    def set_neutral_baseline(self, baseline: Mapping[str, float] | None) -> None:
        self._neutral_baseline = dict(baseline or {})

    def reset(self) -> None:
        self._base.reset()

    def classify(
        self,
        blendshapes: Mapping[str, float] | None,
        *,
        face_count: int = 1,
        allow_multiple_faces: bool = False,
        apply_smoothing: bool = True,
        landmarks: Sequence[Any] | None = None,
        geometry: GeometryFeatures | None = None,
    ) -> HybridClassificationOutcome:
        if face_count <= 0:
            self.reset()
            return HybridClassificationOutcome(
                label=ExpressionLabel.NO_FACE,
                scores={},
                match_score=0.0,
                is_ambiguous=False,
                sad_pattern="none",
                pattern_flags={},
            )
        if face_count > 1 and not allow_multiple_faces:
            self.reset()
            return HybridClassificationOutcome(
                label=ExpressionLabel.MULTIPLE_FACES,
                scores={},
                match_score=0.0,
                is_ambiguous=False,
                sad_pattern="none",
                pattern_flags={},
            )

        sanitized = _sanitize_blendshapes(blendshapes or {})
        if not sanitized:
            self.reset()
            return HybridClassificationOutcome(
                label=ExpressionLabel.UNKNOWN,
                scores={},
                match_score=0.0,
                is_ambiguous=True,
                sad_pattern="none",
                pattern_flags={},
            )
        features = _apply_neutral_baseline(sanitized, self._neutral_baseline)
        geom = geometry if geometry is not None else extract_geometry_features(landmarks)

        enhanced = _enhanced_expression_scores(features, geom)
        geom_boost = float(enhanced.pop("_sad_geom_boost", 0.0))

        pattern, pattern_strength, sad_flags = _sad_pattern_strength(
            features,
            mouth_frown_thr=self.sad_mouth_frown_thr,
            inner_brow_thr=self.sad_inner_brow_thr,
            pout_thr=self.sad_pout_thr,
            max_smile=self.sad_max_smile,
        )
        scream_pattern, scream_strength, scream_flags = _scream_pattern_strength(
            features, geom
        )
        angry_pattern, angry_strength, angry_flags = _angry_pattern_strength(features)
        pattern_flags = {**sad_flags, **scream_flags, **angry_flags}

        sad_hybrid = max(enhanced[ExpressionLabel.SAD.value], pattern_strength, geom_boost)
        enhanced[ExpressionLabel.SAD.value] = sad_hybrid
        enhanced[ExpressionLabel.SCREAM.value] = max(
            enhanced[ExpressionLabel.SCREAM.value], scream_strength
        )
        enhanced[ExpressionLabel.ANGRY.value] = max(
            enhanced[ExpressionLabel.ANGRY.value], angry_strength
        )

        if apply_smoothing:
            self._base._history.append(enhanced)  # noqa: SLF001
            history = self._base._history  # noqa: SLF001
            scores = {
                key: sum(item.get(key, 0.0) for item in history) / len(history)
                for key in enhanced
            }
        else:
            scores = enhanced
        display = self._classify_from_scores(
            scores,
            pattern=pattern,
            pattern_strength=pattern_strength,
            scream_pattern=scream_pattern,
            scream_strength=scream_strength,
            angry_pattern=angry_pattern,
            angry_strength=angry_strength,
        )
        reject_hints: list[str] = []
        if pattern == "none" and scores.get(ExpressionLabel.SAD.value, 0.0) < self._base.thresholds.get(
            ExpressionLabel.SAD, 1.0
        ):
            reject_hints.append("sad_no_pattern")

        return HybridClassificationOutcome(
            label=display.label,
            scores=scores,
            match_score=display.match_score,
            is_ambiguous=display.is_ambiguous,
            sad_pattern=pattern,
            pattern_flags=pattern_flags,
            reject_hints=tuple(reject_hints),
        )

    def _classify_from_scores(
        self,
        scores: dict[str, float],
        *,
        pattern: str,
        pattern_strength: float,
        scream_pattern: str = "none",
        scream_strength: float = 0.0,
        angry_pattern: str = "none",
        angry_strength: float = 0.0,
    ) -> ClassificationOutcome:
        qualified: list[tuple[ExpressionLabel, float]] = []
        for label in self._base.enabled_expressions:
            score = scores.get(label.value, 0.0)
            threshold = self._base._effective_threshold(label)  # noqa: SLF001
            if score >= threshold:
                qualified.append((label, score))

        # Sad pattern can qualify SAD even when legacy score alone would not.
        if (
            pattern != "none"
            and pattern_strength >= self.sad_mouth_frown_thr
            and ExpressionLabel.SAD in self._base.enabled_expressions
        ):
            sad_score = scores.get(ExpressionLabel.SAD.value, 0.0)
            if not any(lbl == ExpressionLabel.SAD for lbl, _ in qualified):
                qualified.append((ExpressionLabel.SAD, sad_score))

        # Scream / angry patterns qualify near-threshold webcam faces similarly.
        if (
            scream_pattern != "none"
            and scream_strength >= 0.40
            and ExpressionLabel.SCREAM in self._base.enabled_expressions
        ):
            scream_score = scores.get(ExpressionLabel.SCREAM.value, 0.0)
            if not any(lbl == ExpressionLabel.SCREAM for lbl, _ in qualified):
                qualified.append((ExpressionLabel.SCREAM, scream_score))

        if (
            angry_pattern != "none"
            and angry_strength >= 0.32
            and ExpressionLabel.ANGRY in self._base.enabled_expressions
        ):
            angry_score = scores.get(ExpressionLabel.ANGRY.value, 0.0)
            if not any(lbl == ExpressionLabel.ANGRY for lbl, _ in qualified):
                qualified.append((ExpressionLabel.ANGRY, angry_score))

        if not qualified:
            top_score = max(scores.values()) if scores else 0.0
            return ClassificationOutcome(
                label=ExpressionLabel.NEUTRAL,
                scores=scores,
                match_score=top_score,
                is_ambiguous=False,
            )

        qualified.sort(key=lambda item: item[1], reverse=True)
        best_label, best_score = qualified[0]
        is_ambiguous = False
        if len(qualified) > 1:
            second_score = qualified[1][1]
            if abs(best_score - second_score) <= self._base.ambiguity_margin:
                is_ambiguous = True

        if is_ambiguous:
            return ClassificationOutcome(
                label=ExpressionLabel.UNKNOWN,
                scores=scores,
                match_score=best_score,
                is_ambiguous=True,
            )

        self._base._stable_label = best_label  # noqa: SLF001
        return ClassificationOutcome(
            label=best_label,
            scores=scores,
            match_score=best_score,
            is_ambiguous=False,
        )