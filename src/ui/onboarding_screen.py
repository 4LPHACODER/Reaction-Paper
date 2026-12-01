"""Skippable first-launch tutorial carousel."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings


class OnboardingScreen(QWidget):
    finished = Signal()
    skipped = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._pages = _tutorial_pages(settings)
        self._index = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 32, 32, 32)
        root.setSpacing(16)

        heading = QLabel("Welcome")
        heading.setObjectName("AppTitle")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(heading)

        self._stack = QStackedWidget()
        for title, body in self._pages:
            page = QWidget()
            lay = QVBoxLayout(page)
            lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
            t = QLabel(title)
            t.setObjectName("HomeTitle")
            t.setAlignment(Qt.AlignmentFlag.AlignCenter)
            b = QLabel(body)
            b.setObjectName("Card")
            b.setWordWrap(True)
            b.setAlignment(Qt.AlignmentFlag.AlignCenter)
            b.setMinimumWidth(420)
            lay.addWidget(t)
            lay.addWidget(b)
            self._stack.addWidget(page)
        root.addWidget(self._stack, stretch=1)

        nav = QHBoxLayout()
        self._skip = QPushButton("Skip")
        self._skip.clicked.connect(self.skipped.emit)
        self._skip.setVisible(settings.enable_onboarding)
        self._back = QPushButton("Back")
        self._back.clicked.connect(self._prev)
        self._back.setEnabled(False)
        self._next = QPushButton("Next")
        self._next.setObjectName("PrimaryButton")
        self._next.clicked.connect(self._next_page)
        nav.addWidget(self._skip)
        nav.addStretch(1)
        nav.addWidget(self._back)
        nav.addWidget(self._next)
        root.addLayout(nav)

        if not settings.show_first_launch_tutorial or not settings.enable_onboarding:
            self.setEnabled(False)

    def page_count(self) -> int:
        return len(self._pages)

    def reset(self) -> None:
        self._index = 0
        self._stack.setCurrentIndex(0)
        self._back.setEnabled(False)
        self._next.setText("Next")

    def _prev(self) -> None:
        if self._index <= 0:
            return
        self._index -= 1
        self._stack.setCurrentIndex(self._index)
        self._back.setEnabled(self._index > 0)
        self._next.setText("Next" if self._index < len(self._pages) - 1 else "Get started")

    def _next_page(self) -> None:
        if self._index >= len(self._pages) - 1:
            self.finished.emit()
            return
        self._index += 1
        self._stack.setCurrentIndex(self._index)
        self._back.setEnabled(True)
        if self._index >= len(self._pages) - 1:
            self._next.setText("Get started")


def _tutorial_pages(settings: Settings) -> list[tuple[str, str]]:
    name = settings.app_name
    return [
        (
            "Make the face",
            "Match the prompt with smile, sad, scream, or angry expressions. "
            "The camera tracks your face in real time.",
        ),
        (
            "Race to match",
            "In Race mode, react quickly for bonus points. "
            "In Survival, wrong faces cost lives — stay sharp.",
        ),
        (
            "Party at home",
            "Multiplayer supports 2–4 players on one machine. "
            "Calibrate each player, then compete for the top score.",
        ),
        (
            "PDF photobooth",
            f"{name} can build shareable PDF reports after a game. "
            "You control capture consent before faces are saved.",
        ),
    ]