"""Compact lives display for survival mode."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.ui.design_system.tokens import dark_tokens

_MAX_LIVES = 3


class PlayerLivesWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("PlayerLives")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        title = QLabel("Lives")
        title.setObjectName("Muted")
        layout.addWidget(title)
        self._icons = QLabel("—")
        self._icons.setObjectName("PlayerLivesIcons")
        self._icons.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._icons, stretch=1)
        self._palette = dark_tokens().palette

    def set_lives(self, lives: int | None, *, show: bool = True) -> None:
        if not show or lives is None:
            self.hide()
            return
        self.show()
        filled = max(0, min(_MAX_LIVES, lives))
        empty = max(0, _MAX_LIVES - filled)
        heart_on = self._palette.error
        heart_off = self._palette.muted_text
        parts = [
            f"<span style='color:{heart_on};font-size:14px;'>♥</span>" for _ in range(filled)
        ]
        parts += [
            f"<span style='color:{heart_off};font-size:14px;'>♡</span>" for _ in range(empty)
        ]
        self._icons.setText(
            f"{' '.join(parts)} <span style='color:{self._palette.secondary_text};'"
            f">({lives})</span>"
        )