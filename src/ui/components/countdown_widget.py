"""Large numeric countdown display."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QProgressBar, QVBoxLayout, QWidget

if TYPE_CHECKING:
    from src.ui.animations.animation_manager import AnimationManager


class CountdownWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self._label = QLabel("—")
        self._label.setObjectName("CountdownNumber")
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._label)
        self._progress = QProgressBar(self)
        self._progress.setObjectName("CountdownProgress")
        self._progress.setTextVisible(False)
        self._progress.setRange(0, 100)
        self._progress.setFixedHeight(6)
        self._progress.hide()
        layout.addWidget(self._progress)
        self._total_seconds: float | None = None
        self._animation_manager: AnimationManager | None = None
        self._last_display: int | None = None
        self.hide()

    def set_animation_manager(self, manager: AnimationManager | None) -> None:
        self._animation_manager = manager

    def set_round_duration(self, seconds: float | None) -> None:
        self._total_seconds = seconds if seconds and seconds > 0 else None

    def countdown_label(self) -> QLabel:
        return self._label

    def set_value(self, remaining: float | None) -> None:
        if remaining is None or remaining <= 0:
            self.hide()
            self._last_display = None
            return
        self.show()
        display = int(remaining) + (1 if remaining % 1 > 0.05 else 0)
        if self._animation_manager is not None and display != self._last_display:
            self._animation_manager.animate_countdown_display(self._label, display)
        else:
            self._label.setText(str(display))
        self._last_display = display

        if self._total_seconds:
            pct = max(0, min(100, int(100 * remaining / self._total_seconds)))
            self._progress.setValue(pct)
            self._progress.show()
        else:
            self._progress.hide()