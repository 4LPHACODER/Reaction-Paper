"""Tests for race-mode strategy hooks."""

from __future__ import annotations

from src.core.enums import RoundResultStatus
from src.multiplayer.reaction_race import RaceModeStrategy


def test_race_never_eliminates() -> None:
    strategy = RaceModeStrategy()
    assert strategy.is_eliminated(0) is False
    assert (
        strategy.lives_after_round(
            current_lives=3,
            status=RoundResultStatus.TIMEOUT,
            round_invalidated=False,
        )
        == 3
    )


def test_race_ends_after_total_rounds() -> None:
    strategy = RaceModeStrategy()
    assert strategy.should_end_match(rounds_completed=8, total_rounds=8) is True
    assert strategy.should_end_match(rounds_completed=3, total_rounds=8) is False
