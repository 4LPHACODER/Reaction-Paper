"""Winner declaration for competitive multiplayer matches."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode
from src.multiplayer.multiplayer_rankings import (
    RankingEntry,
    rank_race_players,
    rank_survival_players,
)


@dataclass(frozen=True)
class WinnerDeclaration:
    winner_ids: tuple[UUID, ...]
    joint_win: bool
    rankings: tuple[RankingEntry, ...]


def declare_winners(
    *,
    mode: MultiplayerCompetitionMode,
    players: list[dict[str, object]],
) -> WinnerDeclaration:
    rankings = (
        rank_race_players(players)
        if mode == MultiplayerCompetitionMode.RACE
        else rank_survival_players(players)
    )
    if not rankings:
        return WinnerDeclaration((), False, ())
    top_rank = rankings[0].rank
    winners = tuple(entry.player_id for entry in rankings if entry.rank == top_rank)
    return WinnerDeclaration(winners, joint_win=len(winners) > 1, rankings=tuple(rankings))
