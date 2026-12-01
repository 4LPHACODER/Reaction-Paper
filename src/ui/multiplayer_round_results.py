"""Brief post-round results before continuing."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget

from src.results.multiplayer_round_result import MultiplayerRoundResult, PlayerRoundResult


class MultiplayerRoundResultsPanel(QFrame):
    continue_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("PausePanel")
        root = QVBoxLayout(self)
        self._title = QLabel("Round Results")
        self._title.setObjectName("AppTitle")
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._title)
        self._summary = QLabel("—")
        self._summary.setWordWrap(True)
        root.addWidget(self._summary)
        btn = QPushButton("Continue")
        btn.setObjectName("PrimaryButton")
        btn.clicked.connect(self.continue_requested.emit)
        root.addWidget(btn)
        self.hide()

    def show_round(self, round_result: MultiplayerRoundResult | None) -> None:
        if round_result is None:
            self.hide()
            return
        lines = [
            f"Target: {round_result.target_expression.value.upper()}",
        ]
        for row in round_result.player_results:
            lines.append(_format_row(row))
        self._summary.setText("\n".join(lines))
        self.show()


def _format_row(row: PlayerRoundResult) -> str:
    outcome = "✓" if row.is_correct else "✗"
    pts = row.total_score
    rt = f"{row.reaction_time_seconds:.2f}s" if row.reaction_time_seconds is not None else "—"
    return f"{outcome} {row.player_name}: {pts} pts ({rt})"


class MultiplayerRoundResultsScreen(QWidget):
    """Standalone round results step (optional stack navigation)."""

    continue_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        self._panel = MultiplayerRoundResultsPanel()
        layout.addWidget(self._panel)
        self._panel.continue_requested.connect(self.continue_requested.emit)

    def set_round(self, round_result: MultiplayerRoundResult | None) -> None:
        self._panel.show_round(round_result)
