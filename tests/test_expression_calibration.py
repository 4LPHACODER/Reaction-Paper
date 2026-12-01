"""Tests for session-scoped expression calibration."""

from __future__ import annotations

from src.ai.expression_calibration import ExpressionCalibrationCollector
from src.core.enums import ExpressionLabel


def _expressions() -> tuple[ExpressionLabel, ...]:
    return (
        ExpressionLabel.SMILE,
        ExpressionLabel.SAD,
        ExpressionLabel.SCREAM,
        ExpressionLabel.ANGRY,
    )


def test_calibration_success_produces_threshold_deltas() -> None:
    collector = ExpressionCalibrationCollector()
    for _ in range(10):
        collector.observe_scores({ExpressionLabel.NEUTRAL.value: 0.05})
    for _ in range(12):
        collector.observe_scores({"smile": 0.85, ExpressionLabel.NEUTRAL.value: 0.05})
        collector.observe_scores({"sad": 0.70})
        collector.observe_scores({"scream": 0.80})
        collector.observe_scores({"angry": 0.75})

    report = collector.build_report(_expressions())
    assert report.success is True
    assert report.suggested_threshold_delta.get("smile", 0.0) > 0.0

    base = {ExpressionLabel.SMILE: 0.60, ExpressionLabel.SAD: 0.50}
    adjusted = report.to_session_thresholds(base, allow_adjustment=True)
    assert adjusted[ExpressionLabel.SMILE] < base[ExpressionLabel.SMILE]

    # Multiplayer fair-play: never apply personalized lowers.
    assert report.to_session_thresholds(base, allow_adjustment=False) == base


def test_calibration_weak_expression_warns() -> None:
    collector = ExpressionCalibrationCollector()
    for _ in range(12):
        collector.observe_scores({"smile": 0.12, ExpressionLabel.NEUTRAL.value: 0.10})

    report = collector.build_report((ExpressionLabel.SMILE,))
    assert report.success is False
    assert any(m.level == "warning" for m in report.messages)