"""Column of per-player score cards."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from PySide6.QtWidgets import QVBoxLayout, QWidget

from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode
from src.multiplayer.multiplayer_game_engine import MultiplayerCompetitor
from src.multiplayer.multiplayer_rankings import (
    RankingEntry,
    rank_race_players,
    rank_survival_players,
)
from src.multiplayer.multiplayer_scoring import MultiplayerScoring
from src.ui.components.player_score_card import PlayerScoreCard
from src.ui.design_system.colors import PlayerColors

if TYPE_CHECKING:
    from config.settings import Settings
    from src.ui.animations.animation_manager import AnimationManager


class MultiplayerScoreboard(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("MultiplayerScoreboard")
        self._layout = QVBoxLayout(self)
        self._layout.setSpacing(8)
        self._cards: dict[UUID, PlayerScoreCard] = {}
        self._mode = MultiplayerCompetitionMode.RACE
        self._scoring: MultiplayerScoring | None = None
        self._animation_manager: AnimationManager | None = None
        self._settings: Settings | None = None
        self._prev_ranks: dict[UUID, int] = {}
        self._default_colors = PlayerColors().as_tuple()

    def set_animation_manager(
        self,
        manager: AnimationManager | None,
        settings: Settings | None = None,
    ) -> None:
        self._animation_manager = manager
        self._settings = settings

    def bind_players(
        self,
        competitors: tuple[MultiplayerCompetitor, ...],
        *,
        slot_colors: dict[int, str],
        mode: MultiplayerCompetitionMode,
        scoring: MultiplayerScoring | None = None,
    ) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._cards.clear()
        self._prev_ranks.clear()
        self._mode = mode
        self._scoring = scoring
        for competitor in competitors:
            color = slot_colors.get(competitor.slot_number)
            if color is None and 1 <= competitor.slot_number <= len(self._default_colors):
                color = self._default_colors[competitor.slot_number - 1]
            color = color or "#888888"
            card = PlayerScoreCard(player_name=competitor.player_name, color=color)
            self._layout.addWidget(card)
            self._cards[competitor.player_id] = card
        self._layout.addStretch(1)

    def refresh(
        self,
        competitors: tuple[MultiplayerCompetitor, ...],
        *,
        status_by_id: dict[UUID, str] | None = None,
    ) -> None:
        rankings = self._rankings(competitors)
        rank_map = {entry.player_id: entry.rank for entry in rankings}
        survival = self._mode == MultiplayerCompetitionMode.SURVIVAL
        dynamic = (
            self._animation_manager is not None
            and self._settings is not None
            and bool(getattr(self._settings, "show_dynamic_leaderboard", True))
        )
        for competitor in competitors:
            card = self._cards.get(competitor.player_id)
            if card is None:
                continue
            streak = 0
            if self._scoring is not None:
                streak = self._scoring.for_player(competitor.player_id).current_streak
            status = (status_by_id or {}).get(competitor.player_id, "Active")
            if competitor.eliminated:
                status = "Eliminated"
            card.update_stats(
                score=competitor.total_score,
                rank=rank_map.get(competitor.player_id),
                streak=streak,
                lives=competitor.lives,
                status=status,
                survival_mode=survival,
                eliminated=competitor.eliminated,
            )
            if dynamic:
                new_rank = rank_map.get(competitor.player_id)
                prev_rank = self._prev_ranks.get(competitor.player_id)
                if (
                    prev_rank is not None
                    and new_rank is not None
                    and prev_rank != new_rank
                ):
                    self._animation_manager.slide(card, edge="left", offset_px=10)
        self._prev_ranks = {
            c.player_id: rank_map[c.player_id]
            for c in competitors
            if c.player_id in rank_map
        }

    def _rankings(self, competitors: tuple[MultiplayerCompetitor, ...]) -> list[RankingEntry]:
        payload = [
            {
                "player_id": c.player_id,
                "slot_number": c.slot_number,
                "total_score": c.total_score,
                "correct_reactions": c.correct_reactions,
                "average_reaction_time": (
                    sum(c.success_times) / len(c.success_times) if c.success_times else None
                ),
                "lives": c.lives,
                "eliminated": c.eliminated,
            }
            for c in competitors
        ]
        if self._mode == MultiplayerCompetitionMode.SURVIVAL:
            return rank_survival_players(payload)
        return rank_race_players(payload)