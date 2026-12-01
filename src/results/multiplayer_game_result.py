"""Aggregated competitive multiplayer session outcome."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from src.core.enums import DifficultyLevel
from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode
from src.results.multiplayer_player_result import MultiplayerPlayerResult
from src.results.multiplayer_round_result import MultiplayerRoundResult

SCHEMA_VERSION = "5.0"


@dataclass
class MultiplayerGameResult:
    schema_version: str = SCHEMA_VERSION
    session_id: UUID = field(default_factory=lambda: UUID(int=0))
    game_mode: str = "multiplayer"
    competition_mode: MultiplayerCompetitionMode = MultiplayerCompetitionMode.RACE
    difficulty: DifficultyLevel = DifficultyLevel.NORMAL
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    total_rounds: int = 0
    completed_rounds: int = 0
    winner_ids: tuple[UUID, ...] = ()
    joint_win: bool = False
    player_results: list[MultiplayerPlayerResult] = field(default_factory=list)
    round_results: list[MultiplayerRoundResult] = field(default_factory=list)
