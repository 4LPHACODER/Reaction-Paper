"""Deterministic ranking helpers for multiplayer modes."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class RankingEntry:
    player_id: UUID
    slot_number: int
    rank: int
    total_score: int
    correct_reactions: int
    average_reaction_time: float | None
    lives_remaining: int | None = None
    eliminated: bool = False


def rank_race_players(
    players: list[dict[str, object]],
) -> list[RankingEntry]:
    """Higher score wins; ties break on faster average reaction, then more correct, then slot."""

    def sort_key(item: dict[str, object]) -> tuple[float, float, int, int]:
        avg = item.get("average_reaction_time")
        avg_key = float(avg) if avg is not None else float("inf")
        return (
            -int(item["total_score"]),  # type: ignore[arg-type]
            avg_key,
            -int(item["correct_reactions"]),  # type: ignore[arg-type]
            int(item["slot_number"]),  # type: ignore[arg-type]
        )

    ordered = sorted(players, key=sort_key)
    return _assign_ranks(ordered)


def rank_survival_players(
    players: list[dict[str, object]],
) -> list[RankingEntry]:
    """Active players outrank eliminated; then lives, score, slot."""

    def sort_key(item: dict[str, object]) -> tuple[int, int, int, int]:
        eliminated = bool(item.get("eliminated"))
        lives = int(item.get("lives", 0))  # type: ignore[arg-type]
        return (
            1 if eliminated else 0,
            -lives,
            -int(item["total_score"]),  # type: ignore[arg-type]
            int(item["slot_number"]),  # type: ignore[arg-type]
        )

    ordered = sorted(players, key=sort_key)
    return _assign_ranks(ordered)


def _assign_ranks(ordered: list[dict[str, object]]) -> list[RankingEntry]:
    entries: list[RankingEntry] = []
    rank = 0
    last_key: tuple[object, ...] | None = None
    for index, item in enumerate(ordered):
        key = _rank_identity(item)
        if key != last_key:
            rank = index + 1
            last_key = key
        entries.append(
            RankingEntry(
                player_id=item["player_id"],  # type: ignore[arg-type]
                slot_number=int(item["slot_number"]),  # type: ignore[arg-type]
                rank=rank,
                total_score=int(item["total_score"]),  # type: ignore[arg-type]
                correct_reactions=int(item.get("correct_reactions", 0)),  # type: ignore[arg-type]
                average_reaction_time=item.get("average_reaction_time"),  # type: ignore[arg-type]
                lives_remaining=item.get("lives"),  # type: ignore[arg-type]
                eliminated=bool(item.get("eliminated", False)),
            )
        )
    return entries


def _rank_identity(item: dict[str, object]) -> tuple[object, ...]:
    return (
        item.get("eliminated"),
        item.get("lives"),
        item.get("total_score"),
        item.get("average_reaction_time"),
        item.get("correct_reactions"),
    )
