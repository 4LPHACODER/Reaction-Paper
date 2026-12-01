"""Aggregated outcome for a completed gameplay session."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from src.core.enums import DifficultyLevel
from src.results.round_result import RoundResult


@dataclass
class GameResult:
    session_id: UUID
    player_id: UUID
    player_name: str
    game_mode: str
    difficulty: DifficultyLevel
    started_at: datetime
    completed_at: datetime
    total_rounds: int
    completed_rounds: int
    correct_reactions: int
    incorrect_reactions: int
    timeout_count: int
    total_score: int
    success_rate: float | None
    average_reaction_time: float | None
    fastest_reaction_time: float | None
    longest_streak: int
    capture_consent: bool
    round_results: list[RoundResult] = field(default_factory=list)
