"""Unit tests for scoring formulas."""

from __future__ import annotations

import pytest

from src.core.enums import RoundResultStatus
from src.game.scoring import ScoringSystem


def test_correct_round_awards_base_only_without_time() -> None:
    scoring = ScoringSystem()
    breakdown = scoring.score_round(
        RoundResultStatus.CORRECT,
        remaining_seconds=0.0,
        total_seconds=5.0,
    )
    assert breakdown.base_score == 100
    assert breakdown.speed_bonus == 0
    assert breakdown.streak_bonus == 0
    assert breakdown.total_score == 100


def test_speed_bonus_floor_and_clamp() -> None:
    scoring = ScoringSystem(max_speed_bonus=50)
    half = scoring.score_round(
        RoundResultStatus.CORRECT,
        remaining_seconds=2.5,
        total_seconds=5.0,
    )
    assert half.speed_bonus == 25

    scoring.reset_streak()
    max_bonus = scoring.score_round(
        RoundResultStatus.CORRECT,
        remaining_seconds=5.0,
        total_seconds=5.0,
    )
    assert max_bonus.speed_bonus == 50

    scoring.reset_streak()
    over = scoring.score_round(
        RoundResultStatus.CORRECT,
        remaining_seconds=10.0,
        total_seconds=5.0,
    )
    assert over.speed_bonus == 50

    scoring.reset_streak()
    zero = scoring.score_round(
        RoundResultStatus.CORRECT,
        remaining_seconds=-1.0,
        total_seconds=5.0,
    )
    assert zero.speed_bonus == 0


def test_streak_bonus_every_third_correct() -> None:
    scoring = ScoringSystem(streak_bonus_points=25, streak_bonus_interval=3)
    totals: list[int] = []
    for _ in range(6):
        breakdown = scoring.score_round(
            RoundResultStatus.CORRECT,
            remaining_seconds=0.0,
            total_seconds=5.0,
        )
        totals.append(breakdown.streak_bonus)
    assert totals == [0, 0, 25, 0, 0, 25]
    assert scoring.longest_streak == 6


def test_unsuccessful_round_resets_streak() -> None:
    scoring = ScoringSystem()
    scoring.score_round(RoundResultStatus.CORRECT, remaining_seconds=0.0, total_seconds=5.0)
    scoring.score_round(RoundResultStatus.CORRECT, remaining_seconds=0.0, total_seconds=5.0)
    assert scoring.current_streak == 2

    timeout = scoring.score_round(
        RoundResultStatus.TIMEOUT,
        remaining_seconds=0.0,
        total_seconds=5.0,
    )
    assert timeout.total_score == 0
    assert scoring.current_streak == 0

    aborted = scoring.score_round(
        RoundResultStatus.ABORTED,
        remaining_seconds=0.0,
        total_seconds=5.0,
    )
    assert aborted.total_score == 0


def test_success_rate_and_average_reaction_time() -> None:
    assert ScoringSystem.success_rate_percent(3, 4) == pytest.approx(75.0)
    assert ScoringSystem.success_rate_percent(0, 0) is None
    assert ScoringSystem.average_reaction_time([1.0, 3.0]) == pytest.approx(2.0)
    assert ScoringSystem.average_reaction_time([]) is None


def test_speed_bonus_disabled() -> None:
    scoring = ScoringSystem(enable_speed_bonus=False)
    breakdown = scoring.score_round(
        RoundResultStatus.CORRECT,
        remaining_seconds=5.0,
        total_seconds=5.0,
    )
    assert breakdown.speed_bonus == 0
