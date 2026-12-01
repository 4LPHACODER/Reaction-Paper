"""Player name, difficulty, and consent setup."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.core.enums import DifficultyLevel
from src.core.exceptions import PlayerNameError
from src.game.difficulty import DifficultyConfig
from src.game.player import validate_player_name


@dataclass(frozen=True)
class PlayerSetupPayload:
    player_name: str
    difficulty: DifficultyConfig
    capture_consent: bool


class _DifficultyCard(QFrame):
    selected = Signal(object)

    def __init__(
        self,
        level: DifficultyLevel,
        config: DifficultyConfig,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.level = level
        self.config = config
        self.setObjectName("DifficultyCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(6)
        title = QLabel(level.value.title())
        title.setObjectName("SectionTitle")
        layout.addWidget(title)
        for text in (
            f"{config.total_rounds} rounds",
            f"{config.round_duration_seconds:.0f}s per round",
            f"{config.match_threshold:.0%} match · {config.expression_hold_ms} ms hold",
        ):
            detail = QLabel(text)
            detail.setObjectName("Muted")
            detail.setWordWrap(True)
            layout.addWidget(detail)
        layout.addStretch(1)
        self._selected = False

    def mousePressEvent(self, event) -> None:  # noqa: ANN001, N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.selected.emit(self.level)
        super().mousePressEvent(event)

    def set_chosen(self, chosen: bool) -> None:
        self._selected = chosen
        self.setProperty("chosen", chosen)
        self.style().unpolish(self)
        self.style().polish(self)


class PlayerSetupScreen(QWidget):
    start_requested = Signal(object)
    back_requested = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._selected_level = DifficultyLevel.NORMAL
        self._cards: dict[DifficultyLevel, _DifficultyCard] = {}
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(48, 40, 48, 32)
        root.setSpacing(20)

        title = QLabel("Player Setup")
        title.setObjectName("HomeTitle")
        root.addWidget(title)

        subtitle = QLabel("Choose your name and difficulty, then start reacting.")
        subtitle.setObjectName("HomeTagline")
        subtitle.setWordWrap(True)
        root.addWidget(subtitle)

        name_row = QHBoxLayout()
        name_lbl = QLabel("Player name")
        name_lbl.setObjectName("SectionTitle")
        name_row.addWidget(name_lbl)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter your name")
        self.name_input.setMaxLength(30)
        self.name_input.setMinimumHeight(40)
        name_row.addWidget(self.name_input, stretch=1)
        root.addLayout(name_row)

        diff_lbl = QLabel("Difficulty")
        diff_lbl.setObjectName("SectionTitle")
        root.addWidget(diff_lbl)
        cards_row = QHBoxLayout()
        cards_row.setSpacing(14)
        for level in (DifficultyLevel.EASY, DifficultyLevel.NORMAL, DifficultyLevel.HARD):
            config = self.settings.difficulty_config(level)
            card = _DifficultyCard(level, config)
            card.selected.connect(self._on_difficulty_selected)
            self._cards[level] = card
            cards_row.addWidget(card, stretch=1)
        root.addLayout(cards_row)
        self._on_difficulty_selected(DifficultyLevel.NORMAL)

        consent_row = QFrame()
        consent_row.setObjectName("SetupConsentRow")
        consent_lay = QVBoxLayout(consent_row)
        consent_lay.setContentsMargins(12, 10, 12, 10)
        consent_lay.setSpacing(6)
        self.consent_check = QCheckBox("I consent to saving reaction photos from this session")
        # Default on when reaction capture is enabled so gallery/PDF get photos;
        # players can still uncheck to opt out.
        self.consent_check.setChecked(bool(getattr(self.settings, "enable_reaction_capture", True)))
        consent_lay.addWidget(self.consent_check)
        privacy = QLabel(
            "Photos stay on this device. Uncheck to skip captures, or delete them from results."
        )
        privacy.setObjectName("Muted")
        privacy.setWordWrap(True)
        consent_lay.addWidget(privacy)
        root.addWidget(consent_row)

        buttons = QHBoxLayout()
        back_btn = QPushButton("Back")
        back_btn.setObjectName("SecondaryButton")
        back_btn.clicked.connect(self.back_requested.emit)
        buttons.addWidget(back_btn)
        buttons.addStretch(1)
        start_btn = QPushButton("Start Game")
        start_btn.setObjectName("PrimaryButton")
        start_btn.setMinimumHeight(44)
        start_btn.setMinimumWidth(160)
        start_btn.clicked.connect(self._on_start)
        buttons.addWidget(start_btn)
        root.addLayout(buttons)
        root.addStretch(1)

    def _on_difficulty_selected(self, level: DifficultyLevel) -> None:
        self._selected_level = level
        for lvl, card in self._cards.items():
            card.set_chosen(lvl == level)

    def _on_start(self) -> None:
        try:
            name = validate_player_name(self.name_input.text())
        except PlayerNameError as exc:
            QMessageBox.warning(self, "Invalid Name", str(exc))
            return
        difficulty = self.settings.difficulty_config(self._selected_level)
        payload = PlayerSetupPayload(
            player_name=name,
            difficulty=difficulty,
            capture_consent=self.consent_check.isChecked(),
        )
        self.start_requested.emit(payload)
