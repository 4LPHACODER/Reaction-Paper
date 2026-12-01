"""Optional single-player expression calibration (skippable)."""

from __future__ import annotations

import contextlib
from dataclasses import dataclass

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget

from config.settings import Settings
from src.ai.detection_result import DetectionResult
from src.ai.expression_calibration import (
    CalibrationReport,
    ExpressionCalibrationCollector,
)
from src.core.enums import ExpressionLabel
from src.ui.camera_worker import CameraWorker


@dataclass
class ExpressionCalibrationPayload:
    report: CalibrationReport | None
    session_thresholds: dict[ExpressionLabel, float] | None


class ExpressionCalibrationScreen(QWidget):
    """Collect score-only observations before single-player sessions."""

    continue_requested = Signal(object)
    skip_requested = Signal()
    back_requested = Signal()
    camera_start_requested = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._worker: CameraWorker | None = None
        self._collector = ExpressionCalibrationCollector()
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        title = QLabel("Expression calibration (optional)")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)
        layout.addWidget(
            QLabel(
                "Make each expression clearly while the camera runs. "
                "No images are stored—only score samples for this session."
            )
        )
        self._status = QTextEdit()
        self._status.setReadOnly(True)
        self._status.setMinimumHeight(140)
        layout.addWidget(self._status)

        row = QVBoxLayout()
        self._start_btn = QPushButton("Start camera")
        self._start_btn.clicked.connect(self.camera_start_requested.emit)
        row.addWidget(self._start_btn)

        self._continue_btn = QPushButton("Apply & continue")
        self._continue_btn.clicked.connect(self._finish)
        row.addWidget(self._continue_btn)

        self._skip_btn = QPushButton("Skip")
        self._skip_btn.clicked.connect(self.skip_requested.emit)
        row.addWidget(self._skip_btn)

        self._back_btn = QPushButton("Back")
        self._back_btn.clicked.connect(self.back_requested.emit)
        row.addWidget(self._back_btn)
        layout.addLayout(row)

    def set_camera_worker(self, worker: CameraWorker | None) -> None:
        if self._worker is worker:
            return
        if self._worker is not None:
            with contextlib.suppress(RuntimeError):
                self._worker.frame_ready.disconnect(self._on_frame)
        self._worker = worker
        if worker is not None:
            worker.frame_ready.connect(self._on_frame)
            if self.settings.enable_neutral_baseline:
                worker.set_show_debug(True)

    def reset_session(self) -> None:
        self._collector.reset()
        self._status.clear()

    def _on_frame(self, _rgb: object, result: object, _clean: object) -> None:
        if not isinstance(result, DetectionResult):
            return
        if result.expression_scores:
            self._collector.observe_scores(dict(result.expression_scores))
        if (
            result.detected_expression == ExpressionLabel.NEUTRAL
            and result.blendshapes
            and self.settings.enable_neutral_baseline
        ):
            self._collector.observe_blendshapes_neutral(dict(result.blendshapes))

    def _finish(self) -> None:
        report = self._collector.build_report(self.settings.enabled_expressions)
        for msg in report.messages:
            self._status.append(f"[{msg.level}] {msg.text}")

        base = {
            ExpressionLabel.SMILE: self.settings.smile_threshold,
            ExpressionLabel.SAD: self.settings.sad_threshold,
            ExpressionLabel.SCREAM: self.settings.scream_threshold,
            ExpressionLabel.ANGRY: self.settings.angry_threshold,
        }
        thresholds = report.to_session_thresholds(base, allow_adjustment=True)
        payload = ExpressionCalibrationPayload(report=report, session_thresholds=thresholds)
        self.continue_requested.emit(payload)