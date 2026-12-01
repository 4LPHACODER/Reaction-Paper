"""Per-player stats card during competitive multiplayer."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.ui.components.player_lives_widget import PlayerLivesWidget
from src.ui.design_system.colors import rgba_from_hex


class PlayerScoreCard(QFrame):
    def __init__(
        self,
        *,
        player_name: str,
        color: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("PlayerScoreCard")
        tint = rgba_from_hex(color, 28)
        self.setStyleSheet(
            f"QFrame#PlayerScoreCard {{ border-left: 4px solid {color}; "
            f"background-color: {tint}; }}"
        )
        root = QVBoxLayout(self)
        root.setSpacing(6)

        header = QHBoxLayout()
        swatch = QLabel(" ")
        swatch.setFixedSize(12, 12)
        swatch.setStyleSheet(f"background: {color}; border-radius: 6px;")
        header.addWidget(swatch)
        self._name = QLabel(player_name)
        self._name.setObjectName("SectionTitle")
        header.addWidget(self._name, stretch=1)
        root.addLayout(header)

        self._score = QLabel("0")
        self._score.setObjectName("SectionTitle")
        score_row = QHBoxLayout()
        score_row.addWidget(QLabel("Score", objectName="Muted"))
        score_row.addWidget(self._score)
        score_row.addStretch(1)
        root.addLayout(score_row)
        self._rank = QLabel("Rank: —")
        self._rank.setObjectName("Muted")
        root.addWidget(self._rank)
        self._streak = QLabel("Streak: 0")
        self._streak.setObjectName("Muted")
        root.addWidget(self._streak)
        self._lives = PlayerLivesWidget()
        root.addWidget(self._lives)
        self._status = QLabel("Waiting")
        self._status.setObjectName("Muted")
        root.addWidget(self._status)
        self._last_score = 0

    def update_stats(
        self,
        *,
        score: int,
        rank: int | None,
        streak: int,
        lives: int | None,
        status: str,
        survival_mode: bool,
        eliminated: bool = False,
    ) -> None:
        self._score.setText(str(score))
        self._last_score = score
        self._rank.setText(f"Rank: {rank if rank is not None else '—'}")
        self._streak.setText(f"Streak: {streak}")
        self._lives.set_lives(lives if survival_mode else None, show=survival_mode)
        label = status
        if eliminated:
            label = "Eliminated"
            self._status.setObjectName("FeedbackWrong")
        else:
            self._status.setObjectName("Muted")
        self._status.setText(label)
        self._status.style().unpolish(self._status)
        self._status.style().polish(self._status)