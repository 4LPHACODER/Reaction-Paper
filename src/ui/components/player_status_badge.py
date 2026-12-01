"""Small readiness / assignment badge."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel

from src.multiplayer.player_slot import AssignmentStatus, PlayerSlot


class PlayerStatusBadge(QLabel):
    def __init__(self, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self.setObjectName("Muted")

    def apply_slot(self, slot: PlayerSlot) -> None:
        if slot.is_ready:
            self.setText("Ready")
            self.setObjectName("StatusOk")
        elif slot.assignment_status == AssignmentStatus.ASSIGNED:
            self.setText("Assigned")
            self.setObjectName("StatusWarn")
        elif slot.assignment_status == AssignmentStatus.LOCKED:
            self.setText("Locked")
            self.setObjectName("StatusOk")
        else:
            self.setText("Unassigned")
            self.setObjectName("Muted")
        self.style().unpolish(self)
        self.style().polish(self)
