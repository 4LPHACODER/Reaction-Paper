"""Survival-mode hooks: lives, elimination, progressive duration."""

from __future__ import annotations

from dataclasses import dataclass

from src.core.enums import RoundResultStatus


@dataclass
class SurvivalModeStrategy:
    """Players lose lives on failed rounds; elimination at zero."""

    def should_end_match(
        self,
        *,
        rounds_completed: int,
        total_rounds: int,
        active_players: int,
    ) -> bool:
        _ = (rounds_completed, total_rounds)
        return active_players <= 1

    def lives_after_round(
        self,
        *,
        current_lives: int,
        status: RoundResultStatus,
        round_invalidated: bool,
    ) -> int:
        if round_invalidated:
            return current_lives
        if status == RoundResultStatus.CORRECT:
            return current_lives
        return max(0, current_lives - 1)

    def is_eliminated(self, lives: int) -> bool:
        return lives <= 0
