"""Final per-player summary for a competitive multiplayer match."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class MultiplayerPlayerResult:
    player_id: UUID
    player_name: str
    slot_number: int
    total_score: int
    correct_reactions: int
    incorrect_reactions: int
    timeout_count: int
    average_reaction_time: float | None
    fastest_reaction_time: float | None
    longest_streak: int
    lives_remaining: int | None
    eliminated: bool
    final_rank: int | None
    capture_consent: bool
