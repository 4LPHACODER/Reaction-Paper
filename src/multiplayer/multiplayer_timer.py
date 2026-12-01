"""Shared countdown and round timers for multiplayer matches."""

from __future__ import annotations

from collections.abc import Callable

from src.game.timer import RoundTimer

Clock = Callable[[], float]


class MultiplayerTimer:
    """Countdown-to-GO plus one shared round timer using a monotonic clock."""

    def __init__(
        self,
        *,
        countdown_seconds: float,
        round_duration_seconds: float,
        clock: Clock,
    ) -> None:
        self._clock = clock
        self._countdown_seconds = float(countdown_seconds)
        self._countdown_remaining: float | None = None
        self._round = RoundTimer(round_duration_seconds, clock=clock)

    @property
    def countdown_remaining(self) -> float | None:
        return self._countdown_remaining

    @property
    def round_timer(self) -> RoundTimer:
        return self._round

    @property
    def round_timed_out(self) -> bool:
        return self._round.timed_out

    def reset_countdown(self, *, seconds: float | None = None) -> None:
        self._countdown_remaining = self._countdown_seconds if seconds is None else float(seconds)

    def advance_countdown(self, delta_seconds: float) -> bool:
        if self._countdown_remaining is None:
            return False
        self._countdown_remaining = max(0.0, self._countdown_remaining - delta_seconds)
        if self._countdown_remaining <= 0:
            self._countdown_remaining = None
            return True
        return False

    def start_round(self, duration_seconds: float) -> None:
        self._round.reset(duration_seconds)
        self._round.start()

    def pause_round(self) -> None:
        self._round.pause()

    def resume_round(self) -> None:
        self._round.resume()

    def poll_round(self, *, now: float | None = None) -> bool:
        return self._round.poll(now=now)

    def cancel(self) -> None:
        self._round.cancel()
