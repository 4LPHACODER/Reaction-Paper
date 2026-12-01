"""Regression: changing target resets classifier; unchanged target does not."""

from __future__ import annotations

from src.ai.expression_classifier import ExpressionClassifier
from src.core.enums import ExpressionLabel
from src.ui.camera_worker import CameraWorker


def test_set_target_expression_resets_classifier_only_on_change(
    monkeypatch,
) -> None:
    # Avoid constructing a full Settings/.env dependency chain for QThread parent.
    resets: list[int] = []

    class CountingClassifier(ExpressionClassifier):
        def reset(self) -> None:  # noqa: D401
            resets.append(1)
            super().reset()

    worker = CameraWorker.__new__(CameraWorker)
    worker._mutex = __import__("PySide6.QtCore", fromlist=["QMutex"]).QMutex()
    worker._target = ExpressionLabel.SMILE
    worker._classifier = CountingClassifier(
        {
            ExpressionLabel.SMILE: 0.6,
            ExpressionLabel.SAD: 0.35,
            ExpressionLabel.SCREAM: 0.65,
            ExpressionLabel.ANGRY: 0.55,
        }
    )

    class Validator:
        def set_target(self, expression) -> None:  # noqa: ANN001
            self.target = expression

    worker._validator = Validator()

    CameraWorker.set_target_expression(worker, ExpressionLabel.SAD)
    assert len(resets) == 1
    CameraWorker.set_target_expression(worker, ExpressionLabel.SAD)
    assert len(resets) == 1
    CameraWorker.set_target_expression(worker, ExpressionLabel.SMILE)
    assert len(resets) == 2
