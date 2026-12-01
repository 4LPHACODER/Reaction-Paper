"""Session-scoped expression calibration from score observations (single-player only)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from src.core.enums import ExpressionLabel

# Cap per-expression observations to bound memory (no image storage).
_MAX_OBSERVATIONS_PER_EXPRESSION = 120
_MIN_OBSERVATIONS = 8
_MIN_SEPARATION_FROM_NEUTRAL = 0.08
_MAX_THRESHOLD_ADJUSTMENT = 0.12


@dataclass(frozen=True)
class CalibrationMessage:
    """Human-readable calibration feedback line."""

    level: str  # "info" | "warning" | "success"
    text: str


@dataclass
class CalibrationReport:
    """Outcome of a calibration session."""

    success: bool
    messages: tuple[CalibrationMessage, ...] = ()
    neutral_baseline: dict[str, float] = field(default_factory=dict)
    neutral_blendshape_baseline: dict[str, float] = field(default_factory=dict)
    expression_peak: dict[str, float] = field(default_factory=dict)
    suggested_threshold_delta: dict[str, float] = field(default_factory=dict)

    def to_session_thresholds(
        self,
        base_thresholds: dict[ExpressionLabel, float],
        *,
        allow_adjustment: bool = True,
    ) -> dict[ExpressionLabel, float]:
        """Return thresholds for single-player sessions.

        Multiplayer must pass ``allow_adjustment=False`` (or use base thresholds only)
        so competitive play keeps shared, non-personalized cutoffs.
        """
        if not allow_adjustment or not self.success:
            return dict(base_thresholds)

        adjusted: dict[ExpressionLabel, float] = {}
        for label, base in base_thresholds.items():
            key = label.value
            delta = self.suggested_threshold_delta.get(key, 0.0)
            lowered = max(0.05, min(base, base - delta))
            adjusted[label] = lowered
        return adjusted


class ExpressionCalibrationCollector:
    """Accumulate expression score vectors during an optional calibration flow."""

    def __init__(self) -> None:
        self._by_expression: dict[str, list[float]] = defaultdict(list)
        self._neutral_scores: list[float] = []
        self._neutral_blendshape_samples: list[dict[str, float]] = []

    def reset(self) -> None:
        self._by_expression.clear()
        self._neutral_scores.clear()
        self._neutral_blendshape_samples.clear()

    def observe_blendshapes_neutral(self, blendshapes: dict[str, float]) -> None:
        """Session-scoped neutral face baseline for hybrid delta features."""
        if not blendshapes:
            return
        if len(self._neutral_blendshape_samples) >= _MAX_OBSERVATIONS_PER_EXPRESSION:
            return
        self._neutral_blendshape_samples.append(
            {key: float(value) for key, value in blendshapes.items()}
        )

    def observe_scores(self, scores: dict[str, float]) -> None:
        if not scores:
            return
        for key, value in scores.items():
            if key == ExpressionLabel.NEUTRAL.value:
                self._neutral_scores.append(float(value))
                continue
            bucket = self._by_expression[key]
            if len(bucket) >= _MAX_OBSERVATIONS_PER_EXPRESSION:
                continue
            bucket.append(float(value))

    def build_report(self, expressions: tuple[ExpressionLabel, ...]) -> CalibrationReport:
        messages: list[CalibrationMessage] = []
        neutral_baseline: dict[str, float] = {}
        expression_peak: dict[str, float] = {}
        suggested_delta: dict[str, float] = {}

        neutral_blendshape_baseline: dict[str, float] = {}
        if self._neutral_blendshape_samples:
            keys = {
                key for sample in self._neutral_blendshape_samples for key in sample
            }
            for key in keys:
                values = [
                    sample.get(key, 0.0) for sample in self._neutral_blendshape_samples
                ]
                neutral_blendshape_baseline[key] = sum(values) / len(values)

        if self._neutral_scores:
            neutral_mean = sum(self._neutral_scores) / len(self._neutral_scores)
            neutral_baseline[ExpressionLabel.NEUTRAL.value] = neutral_mean
        else:
            neutral_mean = 0.0
            messages.append(
                CalibrationMessage(
                    level="warning",
                    text="Relax your face for a few seconds so we can learn your neutral baseline.",
                )
            )

        weak_expressions: list[str] = []
        for label in expressions:
            key = label.value
            samples = self._by_expression.get(key, [])
            if len(samples) < _MIN_OBSERVATIONS:
                weak_expressions.append(key)
                continue
            peak = max(samples)
            expression_peak[key] = peak
            separation = peak - neutral_mean
            if separation < _MIN_SEPARATION_FROM_NEUTRAL:
                weak_expressions.append(key)
                messages.append(
                    CalibrationMessage(
                        level="warning",
                        text=(
                            f"Make your {key} gesture a little clearer, or try brighter,"
                            " even lighting on your face."
                        ),
                    )
                )
            else:
                adjust = min(_MAX_THRESHOLD_ADJUSTMENT, max(0.0, separation * 0.35))
                suggested_delta[key] = adjust

        success = not weak_expressions and bool(expression_peak)
        if success:
            messages.insert(
                0,
                CalibrationMessage(
                    level="success",
                    text="Calibration looks good. These hints apply to this session only.",
                ),
            )
        elif not messages:
            messages.append(
                CalibrationMessage(
                    level="info",
                    text="Perform each target expression a few times, then try again.",
                )
            )

        return CalibrationReport(
            success=success,
            messages=tuple(messages),
            neutral_baseline=neutral_baseline,
            neutral_blendshape_baseline=neutral_blendshape_baseline,
            expression_peak=expression_peak,
            suggested_threshold_delta=suggested_delta,
        )