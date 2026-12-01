"""Webcam assignment and readiness for local multiplayer."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult
from src.multiplayer.multiplayer_manager import MultiplayerManager
from src.multiplayer.multiplayer_session import MultiplayerSession, PlayerRegistration
from src.ui.camera_worker import CameraWorker
from src.ui.components.player_assignment_panel import PlayerAssignmentPanel
from src.ui.components.readiness_indicator import ReadinessIndicator
from src.ui.multiplayer_setup_screen import MultiplayerSetupPayload


class MultiplayerCalibrationScreen(QWidget):
    back_requested = Signal()
    continue_requested = Signal()
    start_match_requested = Signal()
    detection_test_requested = Signal()
    camera_start_requested = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._worker: CameraWorker | None = None
        self.manager: MultiplayerManager | None = None
        self._pick_slot: int | None = None
        self._last_mp: MultiplayerDetectionResult | None = None
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        self._readiness = ReadinessIndicator()
        root.addWidget(self._readiness)

        body = QHBoxLayout()
        self._preview = QLabel("Start camera to assign players.")
        self._preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview.setMinimumSize(640, 360)
        self._preview.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._preview.setStyleSheet(
            "background-color: #0b0e14; border-radius: 12px; color: #8b97ab;"
        )
        body.addWidget(self._preview, stretch=3)

        self._assignment = PlayerAssignmentPanel()
        self._assignment.auto_assign_requested.connect(self._auto_assign)
        self._assignment.reset_requested.connect(self._reset_assignments)
        self._assignment.slot_pick_requested.connect(self._begin_manual_pick)
        body.addWidget(self._assignment, stretch=1)
        root.addLayout(body, stretch=1)

        controls = QHBoxLayout()
        back = QPushButton("← Back")
        back.clicked.connect(self.back_requested.emit)
        start_cam = QPushButton("Start Camera")
        start_cam.clicked.connect(self.camera_start_requested.emit)
        confirm = QPushButton("Confirm Assignments")
        confirm.clicked.connect(self._confirm)
        self._detection_btn = QPushButton("Detection Test")
        self._detection_btn.clicked.connect(self._go_detection_test)
        self._match_btn = QPushButton("Start Match")
        self._match_btn.setObjectName("PrimaryButton")
        self._match_btn.clicked.connect(self._try_start_match)
        controls.addWidget(back)
        controls.addWidget(start_cam)
        controls.addWidget(confirm)
        controls.addWidget(self._detection_btn)
        controls.addStretch(1)
        controls.addWidget(self._match_btn)
        root.addLayout(controls)
        self._competition_enabled = self.settings.enable_multiplayer_competition
        self._cont_btn = QPushButton("Continue to Detection")
        self._cont_btn.clicked.connect(self._try_continue)
        controls.addWidget(self._cont_btn)
        self._detection_btn.setVisible(
            self._competition_enabled and self.settings.enable_multiplayer_capture_test
        )
        self._match_btn.setVisible(self._competition_enabled)
        self._cont_btn.setVisible(not self._competition_enabled)

    def begin_from_payload(self, payload: MultiplayerSetupPayload) -> None:
        config = MultiplayerConfig.from_settings(self.settings)
        self.manager = MultiplayerManager(config=config, settings=self.settings)
        regs = [
            PlayerRegistration(player_name=name, capture_consent=consent)
            for name, consent in payload.registrations
        ]
        session = self.manager.register_players(regs)
        self.manager.start_camera_phase()
        self._assignment.bind_session(session)
        if self._worker is not None:
            self._worker.bind_multiplayer_manager(self.manager)

    def set_camera_worker(self, worker: CameraWorker | None) -> None:
        self._worker = worker
        if worker is not None and self.manager is not None:
            worker.bind_multiplayer_manager(self.manager)

    def on_multiplayer_result(self, result: object) -> None:
        if not isinstance(result, MultiplayerDetectionResult):
            return
        self._last_mp = result
        self._readiness.apply_result(result)
        self._assignment.refresh()
        if self._pick_slot is not None and self.manager is not None:
            self._try_manual_assign(self._pick_slot, result)
            self._pick_slot = None

    def on_frame_ready(self, rgb_frame: object, _result: object, _clean: object) -> None:
        if not isinstance(rgb_frame, np.ndarray):
            return
        h, w, c = rgb_frame.shape
        if c != 3:
            return
        image = QImage(rgb_frame.data, w, h, c * w, QImage.Format.Format_RGB888).copy()
        pix = QPixmap.fromImage(image)
        self._preview.setPixmap(
            pix.scaled(
                self._preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def _tracks_snapshot(self) -> tuple:
        if self._worker is None or self._worker._multi_tracker is None:  # noqa: SLF001
            return ()
        return self._worker._multi_tracker.active_tracks()  # noqa: SLF001

    def _auto_assign(self) -> None:
        if self.manager is None:
            return
        tracks = self._tracks_snapshot()
        self.manager.auto_assign(tracks)

    def _reset_assignments(self) -> None:
        if self.manager is None or self.manager.session is None:
            return
        self.manager.session.reset_tracking_state()
        if self._worker is not None and self._worker._multi_tracker is not None:  # noqa: SLF001
            self._worker._multi_tracker.reset()  # noqa: SLF001

    def _confirm(self) -> None:
        if self.manager is not None:
            self.manager.confirm_assignments()

    def _begin_manual_pick(self, slot_number: int) -> None:
        self._pick_slot = slot_number
        self._preview.setText(f"Click a face on preview for slot {slot_number}…")

    def _try_manual_assign(self, slot_number: int, result: MultiplayerDetectionResult) -> None:
        if self.manager is None:
            return
        tracks = self._tracks_snapshot()
        if not tracks:
            return
        track = tracks[0]
        if len(tracks) > 1 and result.detected_face_count > 1:
            track = tracks[0]
        self.manager.manual_assign(slot_number, track.track_id, tracks)

    def _ready_to_proceed(self) -> bool:
        if self._last_mp is None or not self._last_mp.all_players_ready:
            self._preview.setText("All players must be assigned and ready before continuing.")
            return False
        if self.manager is not None:
            self.manager.enter_ready()
        return True

    def _go_detection_test(self) -> None:
        if not self._ready_to_proceed():
            return
        if self.manager is not None:
            self.manager.enter_detection_test()
        self.detection_test_requested.emit()

    def _try_start_match(self) -> None:
        if not self._ready_to_proceed():
            return
        self.start_match_requested.emit()

    def _try_continue(self) -> None:
        """Legacy continue — detection test when competition is off."""
        if not self._ready_to_proceed():
            return
        if self.manager is not None:
            self.manager.enter_detection_test()
        self.continue_requested.emit()

    @property
    def session(self) -> MultiplayerSession | None:
        if self.manager is None:
            return None
        return self.manager.session
