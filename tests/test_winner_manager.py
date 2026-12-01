"""Tests for winner declaration."""

from __future__ import annotations

from uuid import uuid4

from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode
from src.multiplayer.winner_manager import declare_winners


def test_joint_winners_on_exact_tie() -> None:
    a = uuid4()
    b = uuid4()
    declaration = declare_winners(
        mode=MultiplayerCompetitionMode.RACE,
        players=[
            {
                "player_id": a,
                "slot_number": 1,
                "total_score": 300,
                "correct_reactions": 3,
                "average_reaction_time": 1.0,
            },
            {
                "player_id": b,
                "slot_number": 2,
                "total_score": 300,
                "correct_reactions": 3,
                "average_reaction_time": 1.0,
            },
        ],
    )
    assert declaration.joint_win is True
    assert set(declaration.winner_ids) == {a, b}
