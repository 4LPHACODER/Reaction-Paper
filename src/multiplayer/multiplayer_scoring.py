"""Per-player scoring for competitive multiplayer matches."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING
from uuid import UUID

from src.core.enums import RoundResultStatus
from src.game.scoring import RoundScoreBreakdown, ScoringSystem

if TYPE_CHECKING:
    from config.settings import Settings


@dataclass
class MultiplayerScoring:
    """Independent ``ScoringSystem`` instances with optional first-reaction bonus."""

    template: ScoringSystem = field(default_factory=ScoringSystem)
    enable_first_reaction_bonus: bool = False
    first_reaction_bonus_points: int = 25
    _per_player: dict[UUID, ScoringSystem] = field(default_factory=dict)
    _first_correct_claimed: bool = False

    @classmethod
    def from_settings(
        cls,
        settings: Settings | object | None = None,
        *,
        enable_first_reaction_bonus: bool = False,
        first_reaction_bonus_points: int = 25,
    ) -> MultiplayerScoring:
        template = (
            ScoringSystem.from_settings(settings)  # type: ignore[arg-type]
            if settings is not None
            else ScoringSystem()
        )
        if settings is not None:
            enable_first_reaction_bonus = bool(
                getattr(settings, "enable_first_reaction_bonus", enable_first_reaction_bonus)
            )
            first_reaction_bonus_points = int(
                getattr(settings, "first_reaction_bonus_points", first_reaction_bonus_points)
            )
        return cls(
            template=template,
            enable_first_reaction_bonus=enable_first_reaction_bonus,
            first_reaction_bonus_points=first_reaction_bonus_points,
        )

    def begin_round(self) -> None:
        self._first_correct_claimed = False

    def for_player(self, player_id: UUID) -> ScoringSystem:
        system = self._per_player.get(player_id)
        if system is None:
            system = ScoringSystem(
                correct_score=self.template.correct_score,
                incorrect_score=self.template.incorrect_score,
                timeout_score=self.template.timeout_score,
                enable_speed_bonus=self.template.enable_speed_bonus,
                max_speed_bonus=self.template.max_speed_bonus,
                enable_streak_bonus=self.template.enable_streak_bonus,
                streak_bonus_interval=self.template.streak_bonus_interval,
                streak_bonus_points=self.template.streak_bonus_points,
            )
            self._per_player[player_id] = system
        return system

    def score_round(
        self,
        player_id: UUID,
        status: RoundResultStatus,
        *,
        remaining_seconds: float = 0.0,
        total_seconds: float,
    ) -> tuple[RoundScoreBreakdown, int]:
        breakdown = self.for_player(player_id).score_round(
            status,
            remaining_seconds=remaining_seconds,
            total_seconds=total_seconds,
        )
        bonus = 0
        if (
            status == RoundResultStatus.CORRECT
            and self.enable_first_reaction_bonus
            and not self._first_correct_claimed
        ):
            self._first_correct_claimed = True
            bonus = self.first_reaction_bonus_points
        total = breakdown.total_score + bonus
        if bonus:
            return (
                RoundScoreBreakdown(
                    breakdown.base_score,
                    breakdown.speed_bonus,
                    breakdown.streak_bonus,
                    total,
                ),
                bonus,
            )
        return breakdown, bonus
