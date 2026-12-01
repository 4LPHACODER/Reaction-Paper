"""Multiplayer lobby: player count, names, consent, colors, competition options."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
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
from src.game.player import validate_player_name
from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode


@dataclass(frozen=True)
class MultiplayerPlayerSetup:
    name: str
    capture_consent: bool = False
    group_photo_consent: bool = False


@dataclass(frozen=True)
class MultiplayerSetupPayload:
    players: list[MultiplayerPlayerSetup]
    mode: MultiplayerCompetitionMode
    difficulty: DifficultyLevel

    @property
    def registrations(self) -> list[tuple[str, bool]]:
        return [(p.name, p.capture_consent) for p in self.players]


class _PlayerRow(QWidget):
    def __init__(self, index: int, color: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        swatch = QLabel("  ")
        swatch.setFixedWidth(16)
        swatch.setStyleSheet(f"background: {color}; border-radius: 3px;")
        row.addWidget(swatch)
        row.addWidget(QLabel(f"Player {index}"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Name")
        self.name_input.setMaxLength(30)
        row.addWidget(self.name_input, stretch=1)
        self.consent = QCheckBox("Individual capture")
        self.consent.setChecked(False)
        row.addWidget(self.consent)
        self.group_consent = QCheckBox("Group photo")
        self.group_consent.setChecked(False)
        row.addWidget(self.group_consent)


class MultiplayerSetupScreen(QWidget):
    back_requested = Signal()
    continue_requested = Signal(object)

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._config = MultiplayerConfig.from_settings(settings)
        self._rows: list[_PlayerRow] = []
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 32, 32, 32)
        root.setSpacing(12)

        title = QLabel("Multiplayer Setup")
        title.setObjectName("AppTitle")
        root.addWidget(title)

        subtitle = QLabel("Local multiplayer — 2 to 4 players")
        subtitle.setObjectName("Muted")
        root.addWidget(subtitle)

        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("Mode"))
        self._mode = QComboBox()
        self._mode.addItem("Reaction Race", MultiplayerCompetitionMode.RACE)
        self._mode.addItem("Survival", MultiplayerCompetitionMode.SURVIVAL)
        default_mode = str(
            getattr(self.settings, "multiplayer_competition_mode", "race") or "race"
        ).lower()
        idx = 1 if default_mode == "survival" else 0
        self._mode.setCurrentIndex(idx)
        mode_row.addWidget(self._mode)
        mode_row.addSpacing(24)
        mode_row.addWidget(QLabel("Difficulty"))
        self._difficulty = QComboBox()
        for level in (DifficultyLevel.EASY, DifficultyLevel.NORMAL, DifficultyLevel.HARD):
            self._difficulty.addItem(level.value.title(), level)
        self._difficulty.setCurrentIndex(1)
        mode_row.addWidget(self._difficulty)
        mode_row.addStretch(1)
        root.addLayout(mode_row)

        count_row = QHBoxLayout()
        count_row.addWidget(QLabel("Players"))
        self._count = QComboBox()
        for n in range(self._config.min_players, self._config.max_players + 1):
            self._count.addItem(str(n), n)
        self._count.setCurrentText(str(self._config.default_players))
        self._count.currentIndexChanged.connect(self._rebuild_rows)
        count_row.addWidget(self._count)
        count_row.addStretch(1)
        root.addLayout(count_row)

        self._rows_frame = QFrame()
        self._rows_layout = QVBoxLayout(self._rows_frame)
        root.addWidget(self._rows_frame)

        if not self.settings.enable_multiplayer_competition:
            note = QLabel("Competition mode is disabled in settings — calibration only.")
            note.setObjectName("Muted")
            note.setWordWrap(True)
            root.addWidget(note)

        btn_row = QHBoxLayout()
        back = QPushButton("← Back")
        back.clicked.connect(self.back_requested.emit)
        cont = QPushButton("Continue")
        cont.setObjectName("PrimaryButton")
        cont.clicked.connect(self._on_continue)
        btn_row.addWidget(back)
        btn_row.addStretch(1)
        btn_row.addWidget(cont)
        root.addLayout(btn_row)

        self._rebuild_rows()

    def _rebuild_rows(self) -> None:
        while self._rows_layout.count():
            item = self._rows_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._rows.clear()
        count = int(self._count.currentData())
        colors = self._config.player_colors
        for i in range(1, count + 1):
            color = colors[i - 1] if i <= len(colors) else "#888888"
            row = _PlayerRow(i, color)
            self._rows_layout.addWidget(row)
            self._rows.append(row)

    def _on_continue(self) -> None:
        names: list[str] = []
        players: list[MultiplayerPlayerSetup] = []
        try:
            for row in self._rows:
                name = validate_player_name(row.name_input.text())
                if name.lower() in {n.lower() for n in names}:
                    raise PlayerNameError("Duplicate player names are not allowed")
                names.append(name)
                players.append(
                    MultiplayerPlayerSetup(
                        name=name,
                        capture_consent=row.consent.isChecked(),
                        group_photo_consent=row.group_consent.isChecked(),
                    )
                )
        except PlayerNameError as exc:
            QMessageBox.warning(self, "Invalid setup", str(exc))
            return
        mode = self._mode.currentData()
        difficulty = self._difficulty.currentData()
        self.continue_requested.emit(
            MultiplayerSetupPayload(players=players, mode=mode, difficulty=difficulty)
        )
