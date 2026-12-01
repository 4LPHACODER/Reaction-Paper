"""Tests for multiplayer per-player scoring."""

from __future__ import annotations

from uuid import uuid4

from src.core.enums import RoundResultStatus
from src.multiplayer.multiplayer_scoring import MultiplayerScoring


def test_independent_player_streaks() -> None:
    scoring = MultiplayerScoring(enable_first_reaction_bonus=False)
    a = uuid4()
    b = uuid4()
    scoring.score_round(a, RoundResultStatus.CORRECT, remaining_seconds=1.0, total_seconds=5.0)
    scoring.score_round(a, RoundResultStatus.CORRECT, remaining_seconds=1.0, total_seconds=5.0)
    scoring.score_round(b, RoundResultStatus.CORRECT, remaining_seconds=1.0, total_seconds=5.0)
    assert scoring.for_player(a).current_streak == 2
    assert scoring.for_player(b).current_streak == 1


def test_first_reaction_bonus_once_per_round() -> None:
    scoring = MultiplayerScoring(
        enable_first_reaction_bonus=True,
        first_reaction_bonus_points=30,
    )
    scoring.begin_round()
    first_id = uuid4()
    second_id = uuid4()
    _, bonus1 = scoring.score_round(
        first_id,
        RoundResultStatus.CORRECT,
        remaining_seconds=2.0,
        total_seconds=5.0,
    )
    _, bonus2 = scoring.score_round(
        second_id,
        RoundResultStatus.CORRECT,
        remaining_seconds=2.0,
        total_seconds=5.0,
    )
    assert bonus1 == 30
    assert bonus2 == 0
