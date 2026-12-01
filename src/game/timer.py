"""Monotonic round countdown timer with pause support."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Final

Clock = Callable[[], float]


class RoundTimer:
    """Counts down a round duration using an injectable monotonic clock."""

    def __init__(
        self,
        duration_seconds: float,
        *,
        clock: Clock | None = None,
    ) -> None:
        if duration_seconds <= 0:
            raise ValueError("duration_seconds must be positive")
        self._clock: Final[Clock] = clock or time.monotonic
        self._duration = float(duration_seconds)
        self._started_at: float | None = None
        self._paused_at: float | None = None
        self._paused_total = 0.0
        self._cancelled = False
        self._timed_out = False
        self._timeout_fired = False
        self._on_timeout: Callable[[], None] | None = None

    @property
    def duration_seconds(self) -> float:
        return self._duration

    @property
    def is_running(self) -> bool:
        return self._started_at is not None and not self._cancelled and not self._timed_out

    @property
    def is_paused(self) -> bool:
        return self._paused_at is not None

    @property
    def timed_out(self) -> bool:
        return self._timed_out

    @property
    def remaining_seconds(self) -> float:
        if self._cancelled or self._started_at is None:
            return self._duration
        if self._timed_out:
            return 0.0
        elapsed = self._active_elapsed(self._clock())
        remaining = self._duration - elapsed
        return max(0.0, remaining)

    def set_timeout_callback(self, callback: Callable[[], None] | None) -> None:
        self._on_timeout = callback

    def start(self) -> None:
        self._cancelled = False
        self._timed_out = False
        self._timeout_fired = False
        self._paused_at = None
        self._paused_total = 0.0
        self._started_at = self._clock()

    def pause(self) -> None:
        if not self.is_running or self.is_paused:
            return
        self._paused_at = self._clock()

    def resume(self) -> None:
        if self._paused_at is None or self._started_at is None:
            return
        now = self._clock()
        self._paused_total += now - self._paused_at
        self._paused_at = None

    def cancel(self) -> None:
        self._cancelled = True
        self._paused_at = None

    def reset(self, duration_seconds: float | None = None) -> None:
        if duration_seconds is not None:
            if duration_seconds <= 0:
                raise ValueError("duration_seconds must be positive")
            self._duration = float(duration_seconds)
        self._started_at = None
        self._paused_at = None
        self._paused_total = 0.0
        self._cancelled = False
        self._timed_out = False
        self._timeout_fired = False

    def poll(self, *, now: float | None = None) -> bool:
        """Update timeout state; returns True exactly once when time expires."""
        if self._cancelled or self._started_at is None or self._timed_out:
            return False
        if self.is_paused:
            return False

        current = now if now is not None else self._clock()
        if self._active_elapsed(current) >= self._duration:
            self._timed_out = True
            if not self._timeout_fired:
                self._timeout_fired = True
                if self._on_timeout is not None:
                    self._on_timeout()
                return True
        return False

    def _active_elapsed(self, now: float) -> float:
        if self._started_at is None:
            return 0.0
        pause_overlap = 0.0
        if self._paused_at is not None:
            pause_overlap = now - self._paused_at
        return now - self._started_at - self._paused_total - pause_overlap
