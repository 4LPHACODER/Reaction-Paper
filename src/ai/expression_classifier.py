"""Heuristic facial expression classifier based on blendshape scores."""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass

from src.ai.expression_features import weighted_score
from src.core.constants import AMBIGUITY_MARGIN, EXPRESSION_WEIGHTS, TARGET_EXPRESSIONS
from src.core.enums import ExpressionLabel


def _sanitize_blendshapes(blendshapes: Mapping[str, float]) -> dict[str, float]:
    """Drop non-finite values; clamp finite coefficients to [0, 1]."""
    cleaned: dict[str, float] = {}
    for key, raw in blendshapes.items():
        try:
            value = float(raw)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(value):
            continue
        cleaned[str(key)] = max(0.0, min(1.0, value))
    return cleaned


@dataclass(frozen=True)
class ClassificationOutcome:
    """Result of a single classification step."""

    label: ExpressionLabel
    scores: dict[str, float]
    match_score: float
    is_ambiguous: bool


class ExpressionClassifier:
    """Score and classify facial gestures from blendshape features."""

    def __init__(
        self,
        thresholds: Mapping[ExpressionLabel, float],
        *,
        enabled_expressions: tuple[ExpressionLabel, ...] | None = None,
        smoothing_window: int = 5,
        ambiguity_margin: float = AMBIGUITY_MARGIN,
        enable_hysteresis: bool = False,
        hysteresis_exit_delta: float = 0.05,
    ) -> None:
        self.thresholds = dict(thresholds)
        self.enabled_expressions = enabled_expressions or TARGET_EXPRESSIONS
        self.smoothing_window = max(1, int(smoothing_window))
        self.ambiguity_margin = ambiguity_margin
        self.enable_hysteresis = enable_hysteresis
        self.hysteresis_exit_delta = max(0.0, float(hysteresis_exit_delta))
        self._history: deque[dict[str, float]] = deque(maxlen=self.smoothing_window)
        self._stable_label: ExpressionLabel | None = None

    def reset(self) -> None:
        self._history.clear()
        self._stable_label = None

    def score_expressions(self, blendshapes: Mapping[str, float]) -> dict[str, float]:
        features = _sanitize_blendshapes(blendshapes)
        scores: dict[str, float] = {}
        for label in self.enabled_expressions:
            weights = EXPRESSION_WEIGHTS[label]
            scores[label.value] = weighted_score(features, weights)
        return scores

    def _effective_threshold(self, label: ExpressionLabel) -> float:
        base = self.thresholds.get(label, 1.0)
        if self.enable_hysteresis and self._stable_label == label:
            return max(0.0, base - self.hysteresis_exit_delta)
        return base

    def _smooth(self, scores: dict[str, float]) -> dict[str, float]:
        self._history.append(scores)
        if not self._history:
            return scores
        keys = scores.keys()
        smoothed: dict[str, float] = {}
        for key in keys:
            smoothed[key] = sum(item.get(key, 0.0) for item in self._history) / len(self._history)
        return smoothed

    def classify(
        self,
        blendshapes: Mapping[str, float] | None,
        *,
        face_count: int = 1,
        allow_multiple_faces: bool = False,
        apply_smoothing: bool = True,
    ) -> ClassificationOutcome:
        if face_count <= 0:
            self.reset()
            return ClassificationOutcome(
                label=ExpressionLabel.NO_FACE,
                scores={},
                match_score=0.0,
                is_ambiguous=False,
            )
        if face_count > 1 and not allow_multiple_faces:
            self.reset()
            return ClassificationOutcome(
                label=ExpressionLabel.MULTIPLE_FACES,
                scores={},
                match_score=0.0,
                is_ambiguous=False,
            )

        sanitized = _sanitize_blendshapes(blendshapes or {})
        raw_scores = self.score_expressions(sanitized)
        scores = self._smooth(raw_scores) if apply_smoothing else raw_scores

        if not sanitized:
            self._stable_label = None
            return ClassificationOutcome(
                label=ExpressionLabel.UNKNOWN,
                scores=scores,
                match_score=0.0,
                is_ambiguous=True,
            )

        qualified: list[tuple[ExpressionLabel, float]] = []
        for label in self.enabled_expressions:
            score = scores.get(label.value, 0.0)
            threshold = self._effective_threshold(label)
            if score >= threshold:
                qualified.append((label, score))

        if not qualified:
            self._stable_label = None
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
            if abs(best_score - second_score) <= self.ambiguity_margin:
                is_ambiguous = True

        if is_ambiguous:
            self._stable_label = None
            return ClassificationOutcome(
                label=ExpressionLabel.UNKNOWN,
                scores=scores,
                match_score=best_score,
                is_ambiguous=True,
            )

        self._stable_label = best_label
        return ClassificationOutcome(
            label=best_label,
            scores=scores,
            match_score=best_score,
            is_ambiguous=False,
        )