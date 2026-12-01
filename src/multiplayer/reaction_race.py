"""Race-mode hooks for competitive multiplayer."""

from __future__ import annotations

from dataclasses import dataclass

from src.core.enums import RoundResultStatus


@dataclass
class RaceModeStrategy:
    """Race ends after the configured number of rounds; no eliminations."""

    def should_end_match(
        self,
        *,
        rounds_completed: int,
        total_rounds: int,
        active_players: int = 0,
    ) -> bool:
        _ = active_players
        return rounds_completed >= total_rounds

    def lives_after_round(
        self,
        *,
        current_lives: int,
        status: RoundResultStatus,
        round_invalidated: bool,
    ) -> int:
        _ = (status, round_invalidated)
        return current_lives

    def is_eliminated(self, lives: int) -> bool:
        return False
