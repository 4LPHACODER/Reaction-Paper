"""Shared pre-round countdown for multiplayer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QProgressBar, QVBoxLayout, QWidget

if TYPE_CHECKING:
    from src.ui.animations.animation_manager import AnimationManager


class SharedCountdownWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        hint = QLabel("Get ready…")
        hint.setObjectName("Muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)
        self._value = QLabel("—")
        self._value.setObjectName("CountdownNumber")
        self._value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._value)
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

    def set_total_seconds(self, seconds: float | None) -> None:
        self._total_seconds = seconds if seconds and seconds > 0 else None

    def countdown_label(self) -> QLabel:
        return self._value

    def set_remaining(self, seconds: float | None) -> None:
        if seconds is None or seconds <= 0:
            self.hide()
            self._last_display = None
            return
        self.show()
        display = int(seconds) + (1 if seconds % 1 > 0.05 else 0)
        if self._animation_manager is not None and display != self._last_display:
            self._animation_manager.animate_countdown_display(self._value, display)
        else:
            self._value.setText(str(display))
        self._last_display = display

        if self._total_seconds:
            pct = max(0, min(100, int(100 * seconds / self._total_seconds)))
            self._progress.setValue(pct)
            self._progress.show()
        else:
            self._progress.hide()