"""Application home / main menu — brand-first core-loop entry."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QShowEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from config.settings import Settings

if TYPE_CHECKING:
    from src.ui.animations.animation_manager import AnimationManager

try:
    from PySide6.QtSvgWidgets import QSvgWidget
except ImportError:  # pragma: no cover
    QSvgWidget = None  # type: ignore[misc, assignment]


class HomeScreen(QWidget):
    single_player_requested = Signal()
    multiplayer_requested = Signal()
    ai_test_requested = Signal()
    report_history_requested = Signal()
    match_history_requested = Signal()
    how_to_play_requested = Signal()
    settings_requested = Signal()
    credits_requested = Signal()
    exit_requested = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._animation_manager: AnimationManager | None = None
        self.setObjectName("HomeSurface")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 40, 48, 32)
        layout.setSpacing(18)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        hero = QFrame()
        hero.setObjectName("HomeHero")
        hero_lay = QVBoxLayout(hero)
        hero_lay.setContentsMargins(44, 40, 44, 36)
        hero_lay.setSpacing(12)
        hero_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo_path = _resolve_logo_path(settings)
        if logo_path is not None and QSvgWidget is not None and logo_path.suffix.lower() == ".svg":
            logo = QSvgWidget(str(logo_path))
            logo.setFixedSize(168, 168)
            hero_lay.addWidget(logo, alignment=Qt.AlignmentFlag.AlignCenter)
        elif logo_path is not None and logo_path.is_file():
            pix = QPixmap(str(logo_path))
            if not pix.isNull():
                logo_label = QLabel()
                logo_label.setPixmap(
                    pix.scaled(
                        168,
                        168,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                hero_lay.addWidget(logo_label, alignment=Qt.AlignmentFlag.AlignCenter)

        title = QLabel("REACTION PAPER")
        title.setObjectName("HomeTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_lay.addWidget(title)

        tagline = QLabel(settings.app_tagline or "Face the beat. React on time.")
        tagline.setObjectName("HomeTagline")
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline.setWordWrap(True)
        hero_lay.addWidget(tagline)

        hero_lay.addSpacing(18)

        self._single_btn = QPushButton("Play Single Player")
        self._single_btn.setObjectName("PrimaryButton")
        self._single_btn.setMinimumWidth(340)
        self._single_btn.setMinimumHeight(56)
        self._single_btn.clicked.connect(self.single_player_requested.emit)
        hero_lay.addWidget(self._single_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self._multi_btn = QPushButton("Multiplayer")
        self._multi_btn.setObjectName("SecondaryButton")
        self._multi_btn.setMinimumWidth(340)
        self._multi_btn.setMinimumHeight(48)
        self._multi_btn.setEnabled(settings.enable_multiplayer)
        self._multi_btn.clicked.connect(self.multiplayer_requested.emit)
        hero_lay.addWidget(self._multi_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        multi_hint = QLabel("Local multiplayer — 2 to 4 players")
        multi_hint.setObjectName("Muted")
        multi_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        multi_hint.setVisible(settings.enable_multiplayer)
        hero_lay.addWidget(multi_hint)

        layout.addWidget(hero)

        secondary_host = QFrame()
        secondary_host.setObjectName("HomeUtilityBar")
        secondary = QVBoxLayout(secondary_host)
        secondary.setContentsMargins(0, 0, 0, 0)
        secondary.setSpacing(8)
        secondary.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._ai_btn = QPushButton("AI Testing Dashboard")
        self._ai_btn.setObjectName("SecondaryButton")
        self._ai_btn.setMinimumWidth(280)
        self._ai_btn.clicked.connect(self.ai_test_requested.emit)
        secondary.addWidget(self._ai_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        hist_row = QHBoxLayout()
        hist_row.setSpacing(8)
        self._history_btn = QPushButton("Report History")
        self._history_btn.setObjectName("SecondaryButton")
        self._history_btn.setEnabled(
            settings.enable_pdf_export and getattr(settings, "enable_report_history", True)
        )
        self._history_btn.clicked.connect(self.report_history_requested.emit)
        hist_row.addWidget(self._history_btn)

        self._mp_history_btn = QPushButton("Match History")
        self._mp_history_btn.setObjectName("SecondaryButton")
        self._mp_history_btn.setEnabled(
            settings.enable_multiplayer and getattr(settings, "enable_multiplayer_history", True)
        )
        self._mp_history_btn.clicked.connect(self.match_history_requested.emit)
        hist_row.addWidget(self._mp_history_btn)
        secondary.addLayout(hist_row)

        util_row = QHBoxLayout()
        util_row.setSpacing(8)
        if getattr(settings, "enable_how_to_play", True):
            self._how_btn = QPushButton("How to Play")
            self._how_btn.setObjectName("SecondaryButton")
            self._how_btn.clicked.connect(self.how_to_play_requested.emit)
            util_row.addWidget(self._how_btn)
        else:
            self._how_btn = None
        self._settings_btn = QPushButton("Settings")
        self._settings_btn.setObjectName("SecondaryButton")
        self._settings_btn.clicked.connect(self.settings_requested.emit)
        util_row.addWidget(self._settings_btn)
        self._credits_btn = QPushButton("Credits")
        self._credits_btn.setObjectName("SecondaryButton")
        self._credits_btn.clicked.connect(self.credits_requested.emit)
        util_row.addWidget(self._credits_btn)
        secondary.addLayout(util_row)

        self._exit_btn = QPushButton("Exit")
        self._exit_btn.setObjectName("DangerButton")
        self._exit_btn.setMinimumWidth(180)
        self._exit_btn.clicked.connect(self.exit_requested.emit)
        secondary.addWidget(self._exit_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(secondary_host)

        self._apply_accessibility_labels()

        version = QLabel(f"v{settings.app_version}")
        version.setObjectName("Muted")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)

    def set_animation_manager(self, manager: AnimationManager | None) -> None:
        self._animation_manager = manager

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        super().showEvent(event)
        if self._animation_manager is not None and not bool(
            getattr(self.settings, "enable_reduced_motion", False)
        ):
            self._animation_manager.fade_in(self._single_btn, duration_ms=420)

    def _apply_accessibility_labels(self) -> None:
        if not getattr(self.settings, "enable_accessibility_labels", True):
            return
        self._single_btn.setAccessibleName("Start single player game")
        self._single_btn.setAccessibleDescription("Begin a solo expression challenge session")
        self._multi_btn.setAccessibleName("Start multiplayer game")
        self._multi_btn.setAccessibleDescription("Local competitive mode for two to four players")
        self._ai_btn.setAccessibleName("Open AI testing dashboard")
        self._history_btn.setAccessibleName("Open report history")
        self._mp_history_btn.setAccessibleName("Open match history")
        if self._how_btn is not None:
            self._how_btn.setAccessibleName("How to play")
        self._settings_btn.setAccessibleName("Open settings")
        self._credits_btn.setAccessibleName("Open credits")
        self._exit_btn.setAccessibleName("Exit application")


def _resolve_logo_path(settings: Settings) -> Path | None:
    path = Path(settings.app_logo_path)
    if path.is_file():
        return path
    themed = settings.project_root / "assets" / "branding" / (
        "logo_light.svg" if getattr(settings, "ui_theme", "dark") == "light" else "logo_dark.svg"
    )
    if themed.is_file():
        return themed
    fallback = settings.project_root / "assets" / "branding" / "logo.svg"
    return fallback if fallback.is_file() else None
