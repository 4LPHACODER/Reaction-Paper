"""Round timer with large remaining seconds (round index lives in the game header)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QProgressBar, QVBoxLayout, QWidget


class ProgressWidget(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ProgressRail")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)
        # Kept for API compatibility; round chrome is shown in the game header.
        self.round_label = QLabel("Round 0 / 0")
        self.round_label.setObjectName("SectionTitle")
        self.round_label.hide()
        layout.addWidget(self.round_label)

        self.seconds_label = QLabel("—")
        self.seconds_label.setObjectName("RoundTimerSeconds")
        self.seconds_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.seconds_label)

        self.timer_bar = QProgressBar()
        self.timer_bar.setObjectName("RoundTimerBar")
        self.timer_bar.setRange(0, 1000)
        self.timer_bar.setValue(1000)
        self.timer_bar.setTextVisible(False)
        self.timer_bar.setFixedHeight(16)
        layout.addWidget(self.timer_bar)

        self.time_label = QLabel("Time remaining")
        self.time_label.setObjectName("Muted")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.time_label)
        self._duration = 5.0

    def set_round(self, current: int, total: int) -> None:
        self.round_label.setText(f"Round {current} / {total}")

    def set_duration(self, seconds: float) -> None:
        self._duration = max(0.1, seconds)

    def set_remaining(self, remaining: float | None) -> None:
        if remaining is None:
            self.timer_bar.setValue(0)
            self.timer_bar.setProperty("urgency", "idle")
            self.seconds_label.setText("—")
            self.time_label.setText("Waiting…")
            self._repolish_bar()
            return
        clamped = max(0.0, remaining)
        ratio = int((clamped / self._duration) * 1000)
        self.timer_bar.setValue(ratio)
        self.seconds_label.setText(f"{clamped:.1f}")
        self.time_label.setText("seconds left")
        if clamped / self._duration <= 0.3:
            self.timer_bar.setProperty("urgency", "critical")
        elif clamped / self._duration <= 0.55:
            self.timer_bar.setProperty("urgency", "warn")
        else:
            self.timer_bar.setProperty("urgency", "ok")
        self._repolish_bar()

    def _repolish_bar(self) -> None:
        style = self.timer_bar.style()
        if style is None:
            return
        style.unpolish(self.timer_bar)
        style.polish(self.timer_bar)
