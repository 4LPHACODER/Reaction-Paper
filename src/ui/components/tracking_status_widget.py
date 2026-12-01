"""Per-slot tracking line for calibration UI."""

from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.multiplayer.player_slot import PlayerSlot
from src.ui.components.player_status_badge import PlayerStatusBadge


class TrackingStatusWidget(QWidget):
    def __init__(self, slot: PlayerSlot, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self.slot = slot
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        swatch = QLabel("  ")
        swatch.setFixedWidth(12)
        swatch.setStyleSheet(f"background: {slot.display_color}; border-radius: 2px;")
        self._name = QLabel(slot.player_name)
        self._badge = PlayerStatusBadge()
        row.addWidget(swatch)
        row.addWidget(self._name, stretch=1)
        row.addWidget(self._badge)
        self.refresh()

    def refresh(self) -> None:
        self._badge.apply_slot(self.slot)
        if self.slot.ready_warning:
            self._name.setToolTip(self.slot.ready_warning)
