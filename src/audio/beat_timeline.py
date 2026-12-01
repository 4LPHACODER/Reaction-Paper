"""Beat grid for rhythm-synced gameplay."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BeatTimeline:
    """Monotonic beat timestamps in milliseconds from track start."""

    bpm: float
    beat_times_ms: tuple[int, ...]
    offset_ms: int = 0
    source: str = "manual"

    @property
    def beat_interval_ms(self) -> float:
        if self.bpm <= 0:
            return 0.0
        return 60_000.0 / self.bpm

    def beat_at_index(self, index: int) -> int | None:
        if index < 0 or index >= len(self.beat_times_ms):
            return None
        return self.beat_times_ms[index]

    def duration_for_beats(self, beats: int) -> float:
        """Return round duration in seconds for ``beats`` beat intervals."""
        if beats <= 0 or self.bpm <= 0:
            return 0.0
        return (beats * self.beat_interval_ms) / 1000.0