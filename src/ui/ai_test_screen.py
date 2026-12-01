"""Phase 1 AI testing dashboard (moved from main window)."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.ai.detection_result import DetectionResult
from src.core.enums import ExpressionLabel
from src.ui.camera_worker import CameraWorker
from src.ui.detection_panel import DetectionPanel
from src.utils.logger import get_logger
from src.utils.model_loader import ensure_model_exists

logger = get_logger("ai_test_screen")


class AITestScreen(QWidget):
    """Development dashboard for facial expression recognition."""

    back_requested = Signal()
    camera_start_requested = Signal()
    camera_stop_requested = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._worker: CameraWorker | None = None
        self._landmarks_enabled = settings.enable_face_landmarks
        self._debug_enabled = settings.show_debug_panel
        self._build_ui()
        self._refresh_model_status()

    def set_camera_worker(self, worker: CameraWorker | None) -> None:
        self._worker = worker
        running = worker is not None and worker.isRunning()
        self.start_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        self.restart_button.setEnabled(running)
        if worker is not None:
            worker.set_target_expression(self.detection_panel.current_target())
            worker.set_draw_landmarks(self._landmarks_enabled)
            worker.set_show_debug(self._debug_enabled)
            worker.set_validation_enabled(True)
            worker.set_round_token(None)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        header = QHBoxLayout()
        back_btn = QPushButton("← Main Menu")
        back_btn.clicked.connect(self.back_requested.emit)
        header.addWidget(back_btn)

        title = QLabel(self.settings.app_name)
        title.setObjectName("AppTitle")
        header.addWidget(title)

        phase = QLabel("AI Testing Dashboard")
        phase.setObjectName("PhaseBadge")
        header.addWidget(phase)
        header.addStretch(1)

        self.camera_status = QLabel("Camera: Stopped")
        self.camera_status.setObjectName("StatusWarn")
        header.addWidget(self.camera_status)

        self.model_status = QLabel("Model: Checking…")
        self.model_status.setObjectName("Muted")
        header.addWidget(self.model_status)

        self.webcam_active = QLabel("Webcam inactive")
        self.webcam_active.setObjectName("Muted")
        header.addWidget(self.webcam_active)
        root.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(12)

        preview_card = QFrame()
        preview_card.setObjectName("Card")
        preview_layout = QVBoxLayout(preview_card)
        preview_caption = QLabel("Webcam Preview")
        preview_caption.setObjectName("SectionTitle")
        preview_layout.addWidget(preview_caption)

        self.preview_label = QLabel("Start the camera to begin facial expression testing.")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumSize(720, 480)
        self.preview_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.preview_label.setStyleSheet(
            "background-color: #0b0e14; border-radius: 12px; color: #8b97ab;"
        )
        preview_layout.addWidget(self.preview_label, stretch=1)
        body.addWidget(preview_card, stretch=3)

        self.detection_panel = DetectionPanel()
        self.detection_panel.target_changed.connect(self._on_target_changed)
        body.addWidget(self.detection_panel, stretch=2)
        root.addLayout(body, stretch=1)

        controls = QHBoxLayout()
        self.start_button = QPushButton("Start Camera")
        self.start_button.setObjectName("PrimaryButton")
        self.start_button.clicked.connect(self._request_start_camera)
        controls.addWidget(self.start_button)

        self.stop_button = QPushButton("Stop Camera")
        self.stop_button.setObjectName("DangerButton")
        self.stop_button.clicked.connect(self._request_stop_camera)
        self.stop_button.setEnabled(False)
        controls.addWidget(self.stop_button)

        self.restart_button = QPushButton("Restart Camera")
        self.restart_button.clicked.connect(self._restart_camera)
        self.restart_button.setEnabled(False)
        controls.addWidget(self.restart_button)

        self.landmarks_button = QPushButton("Toggle Landmarks")
        self.landmarks_button.setCheckable(True)
        self.landmarks_button.setChecked(self._landmarks_enabled)
        self.landmarks_button.clicked.connect(self._toggle_landmarks)
        controls.addWidget(self.landmarks_button)

        self.debug_button = QPushButton("Toggle Debug")
        self.debug_button.setCheckable(True)
        self.debug_button.setChecked(self._debug_enabled)
        self.debug_button.clicked.connect(self._toggle_debug)
        controls.addWidget(self.debug_button)

        controls.addStretch(1)
        root.addLayout(controls)

    def _refresh_model_status(self) -> None:
        try:
            ensure_model_exists(self.settings.face_model_path)
            self.model_status.setText("Model: Ready")
            self.model_status.setObjectName("StatusOk")
        except Exception as exc:  # noqa: BLE001
            self.model_status.setText("Model: Missing")
            self.model_status.setObjectName("StatusError")
            logger.warning("Model not ready: %s", exc)
        self.model_status.style().unpolish(self.model_status)
        self.model_status.style().polish(self.model_status)

    def _request_start_camera(self) -> None:
        try:
            ensure_model_exists(self.settings.face_model_path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(
                self,
                "Model Missing",
                f"{exc}\n\nRun: python scripts/download_models.py",
            )
            return
        self.camera_start_requested.emit()

    def _request_stop_camera(self) -> None:
        self.camera_stop_requested.emit()

    def _restart_camera(self) -> None:
        self.camera_stop_requested.emit()
        self.camera_start_requested.emit()

    def _toggle_landmarks(self) -> None:
        self._landmarks_enabled = self.landmarks_button.isChecked()
        if self._worker is not None:
            self._worker.set_draw_landmarks(self._landmarks_enabled)

    def _toggle_debug(self) -> None:
        self._debug_enabled = self.debug_button.isChecked()
        if self._worker is not None:
            self._worker.set_show_debug(self._debug_enabled)

    def _on_target_changed(self, expression: ExpressionLabel) -> None:
        if self._worker is not None:
            self._worker.set_target_expression(expression)

    def on_frame_ready(
        self,
        rgb_frame: object,
        result: object,
        clean_bgr: object | None = None,
    ) -> None:
        del clean_bgr
        if not isinstance(rgb_frame, np.ndarray) or not isinstance(result, DetectionResult):
            return
        self.detection_panel.update_result(result)
        height, width, channels = rgb_frame.shape
        if channels != 3:
            return
        bytes_per_line = channels * width
        image = QImage(
            rgb_frame.data,
            width,
            height,
            bytes_per_line,
            QImage.Format.Format_RGB888,
        ).copy()
        pixmap = QPixmap.fromImage(image)
        self.preview_label.setPixmap(
            pixmap.scaled(
                self.preview_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def on_worker_status(self, status: str) -> None:
        mapping = {
            "starting": ("Camera: Starting…", "StatusWarn"),
            "running": ("Camera: Connected", "StatusOk"),
            "stopped": ("Camera: Stopped", "StatusWarn"),
            "disconnected": ("Camera: Disconnected", "StatusError"),
            "error": ("Camera: Error", "StatusError"),
        }
        text, style = mapping.get(status, (f"Camera: {status}", "Muted"))
        self.camera_status.setText(text)
        self.camera_status.setObjectName(style)
        self.camera_status.style().unpolish(self.camera_status)
        self.camera_status.style().polish(self.camera_status)
        if status in {"stopped", "error", "disconnected"}:
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.webcam_active.setText("Webcam inactive")
            self.webcam_active.setObjectName("Muted")
            self.webcam_active.style().unpolish(self.webcam_active)
            self.webcam_active.style().polish(self.webcam_active)
        elif status == "running":
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.restart_button.setEnabled(True)
            self.webcam_active.setText("Webcam active")
            self.webcam_active.setObjectName("StatusOk")
            self.webcam_active.style().unpolish(self.webcam_active)
            self.webcam_active.style().polish(self.webcam_active)

    def on_model_status(self, ready: bool, message: str) -> None:
        self.model_status.setText("Model: Ready" if ready else f"Model: {message}")
        self.model_status.setObjectName("StatusOk" if ready else "StatusError")
        self.model_status.style().unpolish(self.model_status)
        self.model_status.style().polish(self.model_status)

    def on_worker_error(self, message: str) -> None:
        logger.error("UI reported worker error: %s", message)
        QMessageBox.warning(self, "Camera / AI Error", message)
