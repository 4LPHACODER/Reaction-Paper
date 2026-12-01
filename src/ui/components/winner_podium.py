"""Simple podium display for multiplayer winners."""

from __future__ import annotations

from uuid import UUID

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class WinnerPodium(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(16)
        self._slots: list[QFrame] = []
        slot_names = {1: "PodiumSlotFirst", 2: "PodiumSlotSecond", 3: "PodiumSlotThird"}
        for place in (2, 1, 3):
            frame = QFrame()
            frame.setObjectName(slot_names.get(place, "Card"))
            col = QVBoxLayout(frame)
            col.setContentsMargins(12, 12, 12, 12)
            badge = QLabel({1: "🥇", 2: "🥈", 3: "🥉"}.get(place, "—"))
            badge.setObjectName("PodiumBadge")
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col.addWidget(badge)
            name = QLabel("—")
            name.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col.addWidget(name)
            layout.addWidget(frame)
            self._slots.append(frame)
            frame._name_label = name  # type: ignore[attr-defined]
            frame._place = place  # type: ignore[attr-defined]

    def set_winners(
        self,
        ordered: list[tuple[int, str, UUID]],
        *,
        joint_win: bool,
    ) -> None:
        by_place: dict[int, QLabel] = {
            int(frame._place): frame._name_label  # type: ignore[attr-defined]
            for frame in self._slots
        }
        for label in by_place.values():
            label.setText("—")
        for rank, name, _pid in ordered[:3]:
            label = by_place.get(rank)
            if label is not None:
                suffix = " (tie)" if joint_win and rank == 1 else ""
                label.setText(f"{name}{suffix}")
