"""Scrollable rules reference."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from config.settings import Settings


class HowToPlayScreen(QWidget):
    back_requested = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)

        title = QLabel("How to Play")
        title.setObjectName("AppTitle")
        root.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body_host = QWidget()
        body = QVBoxLayout(body_host)
        body.setAlignment(Qt.AlignmentFlag.AlignTop)
        body.setSpacing(12)

        for heading, text in _sections(settings):
            h = QLabel(heading)
            h.setObjectName("HomeTitle")
            p = QLabel(text)
            p.setWordWrap(True)
            p.setObjectName("Card")
            body.addWidget(h)
            body.addWidget(p)

        scroll.setWidget(body_host)
        root.addWidget(scroll, stretch=1)

        back = QPushButton("Back")
        back.setObjectName("PrimaryButton")
        back.clicked.connect(self.back_requested.emit)
        root.addWidget(back)


def _sections(settings: Settings) -> list[tuple[str, str]]:
    mp = "enabled" if settings.enable_multiplayer else "disabled in this build"
    return [
        (
            "Expressions",
            "Hold smile, sad, scream, or angry when prompted. "
            "Expression detection uses MediaPipe face landmarks.",
        ),
        (
            "Single player",
            "Choose difficulty and rounds, then react on camera. "
            "Scores, streaks, and timers appear in-game when enabled.",
        ),
        (
            "Race mode",
            "Faster correct reactions earn speed bonuses. "
            "Watch the countdown and match before time runs out.",
        ),
        (
            "Survival",
            "Incorrect or missed expressions reduce lives. "
            "The run ends when lives reach zero.",
        ),
        (
            "Multiplayer",
            f"Local {settings.multiplayer_min_players}–{settings.multiplayer_max_players} "
            f"players ({mp}). "
            "Assign faces, calibrate, then play shared rounds.",
        ),
        (
            "Reports & consent",
            "After a game you may preview PDF reports. "
            "Face images are included only when you consent to capture. "
            "Use Report History to browse past exports.",
        ),
    ]