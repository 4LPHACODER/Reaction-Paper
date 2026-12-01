"""Transient status toast for lightweight UI feedback."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class ToastNotification(QFrame):
    """Small banner that auto-hides after a short delay."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ToastNotification")
        self.setVisible(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        self._label = QLabel("")
        self._label.setObjectName("ToastNotificationText")
        self._label.setWordWrap(True)
        layout.addWidget(self._label)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._hide)

    def show_message(self, text: str, *, duration_ms: int = 4500) -> None:
        self._label.setText(text)
        self.setVisible(True)
        self._timer.start(max(800, duration_ms))

    def _hide(self) -> None:
        self.setVisible(False)