"""Live score, streak, match %, and status readout."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

if TYPE_CHECKING:
    from config.settings import Settings
    from src.ui.animations.animation_manager import AnimationManager


class ScoreWidget(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ScoreRail")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        title = QLabel("Score")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)

        self._total_value = QLabel("0")
        self._total_value.setObjectName("ScoreRailTotal")
        layout.addWidget(self._total_value)
        self.total_label = self._total_value

        self.streak_label = QLabel("Streak  0")
        self.streak_label.setObjectName("ScoreStreakChip")
        self.streak_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.streak_label)

        self.match_label = QLabel("Match  —")
        self.match_label.setObjectName("ScoreMatchLabel")
        self.match_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.match_label)

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("ScoreStatusLabel")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.correct_label = QLabel("Correct: 0")
        self.correct_label.setObjectName("Muted")
        layout.addWidget(self.correct_label)
        layout.addStretch(1)

        self._animation_manager: AnimationManager | None = None
        self._settings: Settings | None = None
        self._last_total = 0

    def set_animation_manager(
        self,
        manager: AnimationManager | None,
        settings: Settings | None = None,
    ) -> None:
        self._animation_manager = manager
        self._settings = settings

    def update_from_player(
        self,
        *,
        total_score: int,
        current_streak: int,
        correct: int,
        match_score: float | None = None,
        status_text: str | None = None,
    ) -> None:
        use_animation = (
            self._animation_manager is not None
            and self._settings is not None
            and bool(getattr(self._settings, "show_animated_scores", True))
            and bool(getattr(self._settings, "enable_score_animation", True))
        )
        if use_animation and total_score != self._last_total:
            assert self._animation_manager is not None
            self._animation_manager.animate_score_countup(
                self._total_value,
                self._last_total,
                total_score,
            )
        elif total_score != self._last_total:
            self._total_value.setText(str(total_score))
        self._last_total = total_score
        self.streak_label.setText(f"Streak  {current_streak}")
        self.streak_label.setProperty("hot", current_streak >= 2)
        style = self.streak_label.style()
        if style is not None:
            style.unpolish(self.streak_label)
            style.polish(self.streak_label)
        self.correct_label.setText(f"Correct: {correct}")
        if match_score is None:
            self.match_label.setText("Match  —")
        else:
            self.match_label.setText(f"Match  {match_score * 100:.0f}%")
        if status_text:
            self.status_label.setText(status_text)
