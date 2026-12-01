"""Bottom music / rhythm progress strip (cosmetic — never drives progression)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QWidget


class MusicBar(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("MusicBar")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)

        self.title_label = QLabel("Music off")
        self.title_label.setObjectName("MusicBarTitle")
        layout.addWidget(self.title_label, stretch=2)

        self.progress = QProgressBar()
        self.progress.setObjectName("MusicBarProgress")
        self.progress.setRange(0, 1000)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(10)
        layout.addWidget(self.progress, stretch=5)

        self.time_label = QLabel("0:00 / 0:00")
        self.time_label.setObjectName("Muted")
        layout.addWidget(self.time_label)

        self.beats_label = QLabel("")
        self.beats_label.setObjectName("MusicBarBeats")
        self.beats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.beats_label)

        self.capture_label = QLabel("Captures 0")
        self.capture_label.setObjectName("Muted")
        layout.addWidget(self.capture_label)

    def update_playback(
        self,
        *,
        title: str,
        position_ms: int,
        duration_ms: int,
        playing: bool,
        capture_count: int = 0,
        beat_markers: str = "",
    ) -> None:
        status = "▶" if playing else "❚❚"
        self.title_label.setText(f"{status}  {title}")
        duration_ms = max(0, duration_ms)
        position_ms = max(0, min(position_ms, duration_ms if duration_ms else position_ms))
        if duration_ms > 0:
            self.progress.setValue(int((position_ms / duration_ms) * 1000))
        else:
            self.progress.setValue(0)
        self.time_label.setText(
            f"{_fmt_ms(position_ms)} / {_fmt_ms(duration_ms)}"
        )
        self.beats_label.setText(beat_markers)
        self.capture_label.setText(f"Captures {capture_count}")


def _fmt_ms(ms: int) -> str:
    total_s = max(0, ms) // 1000
    return f"{total_s // 60}:{total_s % 60:02d}"
