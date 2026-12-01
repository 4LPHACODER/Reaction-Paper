"""About and third-party credits."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from config.settings import Settings


class CreditsScreen(QWidget):
    back_requested = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Credits")
        title.setObjectName("AppTitle")
        root.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        host = QWidget()
        body = QVBoxLayout(host)
        body.setAlignment(Qt.AlignmentFlag.AlignTop)
        body.setSpacing(10)

        intro = QLabel(
            f"{settings.app_name} — Phase 7 (v{settings.app_version})\n"
            f"{settings.app_tagline}"
        )
        intro.setObjectName("HomeTagline")
        intro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.addWidget(intro)

        for heading, text in _credit_blocks():
            h = QLabel(heading)
            h.setObjectName("HomeTitle")
            p = QLabel(text)
            p.setWordWrap(True)
            p.setObjectName("Muted")
            body.addWidget(h)
            body.addWidget(p)

        mit = QLabel(
            f"{settings.app_name} is open source under the MIT License "
            "(see LICENSE in the repository). Copyright (c) 2026 Reaction Paper contributors."
        )
        mit.setWordWrap(True)
        mit.setObjectName("Muted")
        body.addWidget(mit)

        licenses = QLabel(
            "Sound, image, and font assets ship under their respective licenses "
            "in the repository assets/ tree."
        )
        licenses.setWordWrap(True)
        licenses.setObjectName("Card")
        body.addWidget(licenses)

        scroll.setWidget(host)
        root.addWidget(scroll, stretch=1)

        back = QPushButton("Back")
        back.setObjectName("PrimaryButton")
        back.clicked.connect(self.back_requested.emit)
        root.addWidget(back)


def _credit_blocks() -> list[tuple[str, str]]:
    return [
        (
            "Face AI",
            "Google MediaPipe — face landmarker and expression features.",
        ),
        (
            "Desktop UI",
            "Qt for Python (PySide6) — widgets, multimedia, and SVG rendering.",
        ),
        (
            "PDF reports",
            "ReportLab — PDF generation for game and multiplayer sessions.",
        ),
        (
            "Team",
            "Reaction Paper contributors — Phases 1–7: gameplay, multiplayer, "
            "PDF reports, UI/UX, packaging, and tests.",
        ),
    ]