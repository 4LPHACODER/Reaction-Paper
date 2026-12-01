"""Unit tests for round timers."""

from __future__ import annotations

import pytest

from src.game.timer import RoundTimer


class FakeClock:
    def __init__(self, start: float = 0.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_remaining_time_and_timeout_callback() -> None:
    clock = FakeClock()
    fired = {"count": 0}
    timer = RoundTimer(5.0, clock=clock)
    timer.set_timeout_callback(lambda: fired.__setitem__("count", fired["count"] + 1))
    timer.start()

    clock.advance(2.0)
    timer.poll()
    assert timer.remaining_seconds == pytest.approx(3.0)

    clock.advance(3.0)
    assert timer.poll() is True
    assert timer.timed_out is True
    assert fired["count"] == 1
    # duplicate polls must not re-fire
    assert timer.poll() is False
    assert fired["count"] == 1


def test_pause_excludes_elapsed_time() -> None:
    clock = FakeClock()
    timer = RoundTimer(5.0, clock=clock)
    timer.start()

    clock.advance(2.0)
    timer.pause()
    clock.advance(10.0)
    assert timer.remaining_seconds == pytest.approx(3.0)

    timer.resume()
    clock.advance(3.0)
    assert timer.poll() is True


def test_cancel_prevents_timeout() -> None:
    clock = FakeClock()
    fired = {"count": 0}
    timer = RoundTimer(1.0, clock=clock)
    timer.set_timeout_callback(lambda: fired.__setitem__("count", fired["count"] + 1))
    timer.start()
    timer.cancel()
    clock.advance(5.0)
    assert timer.poll() is False
    assert fired["count"] == 0


def test_reset_clears_state() -> None:
    clock = FakeClock()
    timer = RoundTimer(2.0, clock=clock)
    timer.start()
    clock.advance(2.5)
    timer.poll()
    assert timer.timed_out is True

    timer.reset(duration_seconds=4.0)
    assert timer.timed_out is False
    timer.start()
    assert timer.remaining_seconds == pytest.approx(4.0)
