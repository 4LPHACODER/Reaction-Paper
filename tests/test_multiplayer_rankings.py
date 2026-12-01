"""Tests for deterministic multiplayer rankings."""

from __future__ import annotations

from uuid import uuid4

from src.multiplayer.multiplayer_rankings import rank_race_players, rank_survival_players


def test_race_ranking_breaks_ties_on_reaction_time() -> None:
    fast = uuid4()
    slow = uuid4()
    ranked = rank_race_players(
        [
            {
                "player_id": slow,
                "slot_number": 1,
                "total_score": 200,
                "correct_reactions": 2,
                "average_reaction_time": 1.2,
            },
            {
                "player_id": fast,
                "slot_number": 2,
                "total_score": 200,
                "correct_reactions": 2,
                "average_reaction_time": 0.6,
            },
        ]
    )
    assert ranked[0].player_id == fast
    assert ranked[1].player_id == slow


def test_survival_ranking_prefers_active_players() -> None:
    alive = uuid4()
    out = uuid4()
    ranked = rank_survival_players(
        [
            {
                "player_id": out,
                "slot_number": 1,
                "total_score": 500,
                "lives": 0,
                "eliminated": True,
            },
            {
                "player_id": alive,
                "slot_number": 2,
                "total_score": 100,
                "lives": 1,
                "eliminated": False,
            },
        ]
    )
    assert ranked[0].player_id == alive
