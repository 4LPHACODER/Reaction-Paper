"""Immutable multiplayer round outcomes."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.core.enums import ExpressionLabel, FailureReason, RoundResultStatus


@dataclass(frozen=True)
class PlayerRoundResult:
    """One competitor's outcome for a synchronized multiplayer round."""

    player_id: UUID
    player_name: str
    slot_number: int
    detected_expression: ExpressionLabel | None
    expression_match_score: float | None
    is_correct: bool
    result_status: RoundResultStatus
    failure_reason: FailureReason
    reaction_time_seconds: float | None
    remaining_time_seconds: float | None
    base_score: int
    speed_bonus: int
    streak_bonus: int
    first_reaction_bonus: int
    total_score: int
    locked: bool


@dataclass(frozen=True)
class MultiplayerRoundResult:
    """Shared round envelope with per-player locked results."""

    round_id: UUID
    round_number: int
    session_id: UUID
    target_expression: ExpressionLabel
    round_duration_seconds: float
    invalidated: bool
    player_results: tuple[PlayerRoundResult, ...]
    completed_at: datetime
