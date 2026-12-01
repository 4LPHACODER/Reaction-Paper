"""Session-wide readiness summary."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel

from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult


class ReadinessIndicator(QLabel):
    def __init__(self, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self.setObjectName("Muted")
        self.setText("Readiness: —")

    def apply_result(self, result: MultiplayerDetectionResult | None) -> None:
        if result is None:
            self.setText("Readiness: —")
            self.setObjectName("Muted")
        elif result.all_players_ready:
            self.setText(
                f"All ready ({result.ready_player_count}/{result.registered_player_count})"
            )
            self.setObjectName("StatusOk")
        else:
            self.setText(
                f"Waiting ({result.ready_player_count}/{result.registered_player_count} ready)"
            )
            self.setObjectName("StatusWarn")
        self.style().unpolish(self)
        self.style().polish(self)
