"""Compact per-player status card for multiplayer detection."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from src.multiplayer.player_detection_result import PlayerDetectionResult


class PlayerCard(QFrame):
    def __init__(self, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setSpacing(4)
        self._name = QLabel("—")
        self._name.setObjectName("SectionTitle")
        self._expr = QLabel("Detected: —")
        self._match = QLabel("Match: —")
        self._hold = QLabel("Hold: —")
        self._tracking = QLabel("Track: —")
        for w in (self._name, self._expr, self._match, self._hold, self._tracking):
            layout.addWidget(w)

    def apply_result(self, result: PlayerDetectionResult | None) -> None:
        if result is None:
            self._name.setText("—")
            self._expr.setText("Detected: —")
            self._match.setText("Match: —")
            self._hold.setText("Hold: —")
            self._tracking.setText("Track: —")
            return
        self._name.setText(f"{result.player_name} (#{result.slot_number})")
        target = result.target_expression.value if result.target_expression else "—"
        self._expr.setText(f"Detected: {result.detected_expression.value} → {target}")
        self._match.setText(f"Match: {result.match_score * 100:.0f}%")
        self._hold.setText(f"Hold: {result.hold_duration_ms:.0f} ms")
        self._tracking.setText(f"Track: {result.tracking_state.value}")

    def set_accent_color(self, hex_color: str) -> None:
        self.setStyleSheet(f"PlayerCard {{ border-left: 4px solid {hex_color}; }}")
