"""Single ranking row for results screens."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.multiplayer.multiplayer_rankings import RankingEntry
from src.ui.design_system.colors import PlayerColors, rgba_from_hex


class RankingCard(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("RankingCard")
        row = QHBoxLayout(self)
        self._rank = QLabel("#—")
        self._rank.setObjectName("SectionTitle")
        self._rank.setMinimumWidth(48)
        row.addWidget(self._rank)
        details = QVBoxLayout()
        self._name = QLabel("Player")
        self._name.setObjectName("SectionTitle")
        details.addWidget(self._name)
        self._meta = QLabel("—")
        self._meta.setObjectName("Muted")
        self._meta.setWordWrap(True)
        details.addWidget(self._meta)
        row.addLayout(details, stretch=1)
        self._player_colors = PlayerColors()

    def apply_entry(self, entry: RankingEntry, *, player_name: str) -> None:
        self._rank.setText(f"#{entry.rank}")
        self._name.setText(player_name)
        avg = (
            f"{entry.average_reaction_time:.2f}s"
            if entry.average_reaction_time is not None
            else "—"
        )
        lives = f" · Lives {entry.lives_remaining}" if entry.lives_remaining is not None else ""
        self._meta.setText(
            f"Score {entry.total_score} · Correct {entry.correct_reactions} · Avg {avg}{lives}"
        )
        if entry.rank == 1:
            accent = self._player_colors.player_1
            self.setStyleSheet(
                f"QFrame#RankingCard {{ border: 2px solid {accent}; "
                f"background-color: {rgba_from_hex(accent, 24)}; border-radius: 12px; }}"
            )
        else:
            self.setStyleSheet("")