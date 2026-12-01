"""Tests for survival-mode strategy hooks."""

from __future__ import annotations

from src.core.enums import RoundResultStatus
from src.multiplayer.reaction_survival import SurvivalModeStrategy


def test_survival_deducts_life_on_fail_only() -> None:
    strategy = SurvivalModeStrategy()
    assert (
        strategy.lives_after_round(
            current_lives=3,
            status=RoundResultStatus.TIMEOUT,
            round_invalidated=False,
        )
        == 2
    )
    assert (
        strategy.lives_after_round(
            current_lives=3,
            status=RoundResultStatus.CORRECT,
            round_invalidated=False,
        )
        == 3
    )


def test_invalidated_round_preserves_lives() -> None:
    strategy = SurvivalModeStrategy()
    assert (
        strategy.lives_after_round(
            current_lives=3,
            status=RoundResultStatus.TIMEOUT,
            round_invalidated=True,
        )
        == 3
    )


def test_survival_ends_with_one_active_player() -> None:
    strategy = SurvivalModeStrategy()
    assert (
        strategy.should_end_match(
            rounds_completed=0,
            total_rounds=10,
            active_players=1,
        )
        is True
    )
