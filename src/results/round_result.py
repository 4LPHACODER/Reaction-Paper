"""Structured data for one completed round."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import UUID

from src.capture.reaction_moment import CaptureMomentRecord
from src.core.enums import ExpressionLabel, FailureReason, RoundResultStatus


@dataclass(frozen=True)
class RoundResult:
    round_id: UUID
    round_number: int
    session_id: UUID
    player_id: UUID
    target_expression: ExpressionLabel
    detected_expression: ExpressionLabel | None
    expression_match_score: float | None
    is_correct: bool
    result_status: RoundResultStatus
    failure_reason: FailureReason
    reaction_time_seconds: float | None
    round_duration_seconds: float
    remaining_time_seconds: float | None
    base_score: int
    speed_bonus: int
    streak_bonus: int
    total_score: int
    capture_path: Path | None
    capture_timestamp: datetime | None
    completed_at: datetime
    capture_moments: tuple[CaptureMomentRecord, ...] = ()
