"""Map music playback position to round/challenge boundaries."""

from __future__ import annotations

from src.audio.beat_timeline import BeatTimeline


class MusicSynchronizer:
    """Lightweight beat index helper for rhythm mode."""

    def __init__(self, timeline: BeatTimeline, *, beats_per_challenge: int) -> None:
        if beats_per_challenge <= 0:
            raise ValueError("beats_per_challenge must be positive")
        self._timeline = timeline
        self._beats_per_challenge = beats_per_challenge

    @property
    def timeline(self) -> BeatTimeline:
        return self._timeline

    @property
    def beats_per_challenge(self) -> int:
        return self._beats_per_challenge

    def challenge_duration_seconds(self) -> float:
        return self._timeline.duration_for_beats(self._beats_per_challenge)

    def beat_index_at_position_ms(self, position_ms: int) -> int:
        beats = self._timeline.beat_times_ms
        if not beats:
            return 0
        if position_ms <= beats[0]:
            return 0
        idx = 0
        for i, beat_ms in enumerate(beats):
            if beat_ms <= position_ms:
                idx = i
            else:
                break
        return idx

    def round_boundary_beat(self, round_number: int) -> int | None:
        """Beat index aligned to the start of ``round_number`` (1-based)."""
        if round_number < 1:
            return None
        target = (round_number - 1) * self._beats_per_challenge
        beat = self._timeline.beat_at_index(target)
        return beat