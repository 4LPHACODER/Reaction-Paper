"""Multiplayer expression detection test (no scoring)."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.capture.multiplayer_capture import MultiplayerCapture
from src.core.enums import ExpressionLabel
from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult
from src.multiplayer.multiplayer_manager import MultiplayerManager
from src.ui.camera_worker import CameraWorker
from src.ui.components.player_card import PlayerCard


class MultiplayerDetectionScreen(QWidget):
    lobby_requested = Signal()
    home_requested = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._worker: CameraWorker | None = None
        self.manager: MultiplayerManager | None = None
        self._capture: MultiplayerCapture | None = None
        self._cards: list[PlayerCard] = []
        self._shared_mode = True
        self._landmarks = settings.enable_face_landmarks
        self._last_mp: MultiplayerDetectionResult | None = None
        self._last_clean: np.ndarray | None = None
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)

        mode_row = QHBoxLayout()
        self._shared_radio = QRadioButton("Shared target")
        self._shared_radio.setChecked(True)
        self._individual_radio = QRadioButton("Individual targets")
        grp = QButtonGroup(self)
        grp.addButton(self._shared_radio)
        grp.addButton(self._individual_radio)
        self._shared_radio.toggled.connect(self._on_mode_toggled)
        mode_row.addWidget(self._shared_radio)
        mode_row.addWidget(self._individual_radio)
        mode_row.addStretch(1)
        root.addLayout(mode_row)

        expr_row = QHBoxLayout()
        self._expr_buttons: dict[ExpressionLabel, QPushButton] = {}
        for expr in (
            ExpressionLabel.SMILE,
            ExpressionLabel.SAD,
            ExpressionLabel.SCREAM,
            ExpressionLabel.ANGRY,
        ):
            btn = QPushButton(expr.value.title())
            btn.clicked.connect(lambda _=False, e=expr: self._set_expression(e))
            expr_row.addWidget(btn)
            self._expr_buttons[expr] = btn
        root.addLayout(expr_row)

        body = QHBoxLayout()
        self._preview = QLabel("Camera preview")
        self._preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview.setMinimumSize(640, 360)
        self._preview.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        body.addWidget(self._preview, stretch=3)

        self._cards_host = QVBoxLayout()
        body.addLayout(self._cards_host, stretch=1)
        root.addLayout(body, stretch=1)

        tools = QHBoxLayout()
        self._landmarks_btn = QPushButton("Toggle Landmarks")
        self._landmarks_btn.setCheckable(True)
        self._landmarks_btn.setChecked(self._landmarks)
        self._landmarks_btn.clicked.connect(self._toggle_landmarks)
        capture_btn = QPushButton("Capture Authorized Players")
        capture_btn.clicked.connect(self._capture_consented)
        lobby_btn = QPushButton("Return to Lobby")
        lobby_btn.clicked.connect(self.lobby_requested.emit)
        home_btn = QPushButton("Main Menu")
        home_btn.clicked.connect(self.home_requested.emit)
        tools.addWidget(self._landmarks_btn)
        tools.addWidget(capture_btn)
        tools.addStretch(1)
        tools.addWidget(lobby_btn)
        tools.addWidget(home_btn)
        root.addLayout(tools)

    def bind_manager(self, manager: MultiplayerManager) -> None:
        self.manager = manager
        while self._cards_host.count():
            item = self._cards_host.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._cards.clear()
        if manager.session is None:
            return
        self._capture = MultiplayerCapture(manager.session.session_id, manager.config)
        for slot in manager.session.slots:
            card = PlayerCard()
            card.set_accent_color(slot.display_color)
            self._cards_host.addWidget(card)
            self._cards.append(card)

    def set_camera_worker(self, worker: CameraWorker | None) -> None:
        self._worker = worker
        if worker is not None and self.manager is not None:
            worker.bind_multiplayer_manager(self.manager)

    def on_multiplayer_result(self, result: object) -> None:
        if not isinstance(result, MultiplayerDetectionResult):
            return
        self._last_mp = result
        by_slot = {pr.slot_number: pr for pr in result.player_results}
        for index, card in enumerate(self._cards, start=1):
            card.apply_result(by_slot.get(index))

    def on_frame_ready(self, rgb_frame: object, _result: object, clean_bgr: object) -> None:
        self._last_clean = clean_bgr
        if not isinstance(rgb_frame, np.ndarray):
            return
        h, w, c = rgb_frame.shape
        image = QImage(rgb_frame.data, w, h, c * w, QImage.Format.Format_RGB888).copy()
        pix = QPixmap.fromImage(image)
        self._preview.setPixmap(
            pix.scaled(
                self._preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def _on_mode_toggled(self, shared_checked: bool) -> None:
        self._shared_mode = shared_checked
        if self._worker is None:
            return
        if shared_checked:
            self._worker.set_shared_target(ExpressionLabel.SMILE)

    def _set_expression(self, expr: ExpressionLabel) -> None:
        if self._worker is None or self.manager is None or self.manager.session is None:
            return
        if self._shared_mode:
            self._worker.set_shared_target(expr)
        else:
            mapping = {s.slot_number: expr for s in self.manager.session.slots}
            self._worker.set_individual_targets(mapping)

    def _toggle_landmarks(self) -> None:
        self._landmarks = self._landmarks_btn.isChecked()
        if self._worker is not None:
            self._worker.set_draw_landmarks(self._landmarks)

    def _capture_consented(self) -> None:
        if self._capture is None or self.manager is None or self.manager.session is None:
            return
        last = getattr(self, "_last_mp", None)
        clean = getattr(self, "_last_clean", None)
        if (
            not isinstance(last, MultiplayerDetectionResult)
            or clean is None
            or not isinstance(clean, np.ndarray)
        ):
            QMessageBox.information(self, "Capture", "No frame available yet.")
            return
        self._last_mp = last
        saved = 0
        boxes = tuple(pr.bounding_box for pr in last.player_results if pr.bounding_box is not None)
        for pr in last.player_results:
            if pr.bounding_box is None or pr.track_id is None:
                continue
            others = tuple(b for b in boxes if b is not pr.bounding_box)
            try:
                path = self._capture.capture_test(
                    slot_number=pr.slot_number,
                    frame=clean,
                    bounding_box=pr.bounding_box,
                    track_id=pr.track_id,
                    assigned_track_id=pr.track_id,
                    capture_consent=pr.capture_consent,
                    other_boxes=others,
                )
                if path is not None:
                    saved += 1
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "Capture failed", str(exc))
                return
        QMessageBox.information(self, "Capture", f"Saved {saved} authorized capture(s).")
