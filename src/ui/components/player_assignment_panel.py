"""List of slots with assignment controls for calibration."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget

from src.multiplayer.multiplayer_session import MultiplayerSession
from src.ui.components.tracking_status_widget import TrackingStatusWidget


class PlayerAssignmentPanel(QWidget):
    auto_assign_requested = Signal()
    reset_requested = Signal()
    slot_pick_requested = Signal(int)

    def __init__(self, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self._rows: list[TrackingStatusWidget] = []
        root = QVBoxLayout(self)
        self._list_host = QVBoxLayout()
        root.addLayout(self._list_host)
        auto_btn = QPushButton("Auto Assign")
        auto_btn.clicked.connect(self.auto_assign_requested.emit)
        reset_btn = QPushButton("Reset Assignments")
        reset_btn.clicked.connect(self.reset_requested.emit)
        root.addWidget(auto_btn)
        root.addWidget(reset_btn)

    def bind_session(self, session: MultiplayerSession) -> None:
        while self._list_host.count():
            item = self._list_host.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._rows.clear()
        for slot in session.slots:
            row = TrackingStatusWidget(slot)
            pick = QPushButton("Select")
            slot_no = slot.slot_number
            pick.clicked.connect(lambda _=False, n=slot_no: self.slot_pick_requested.emit(n))
            host = QWidget()
            lay = QVBoxLayout(host)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.addWidget(row)
            lay.addWidget(pick)
            self._list_host.addWidget(host)
            self._rows.append(row)

    def refresh(self) -> None:
        for row in self._rows:
            row.refresh()
