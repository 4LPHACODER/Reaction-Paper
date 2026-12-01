"""Immutable snapshot models for PDF report generation (schema 3.0)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from uuid import UUID

SCHEMA_VERSION = "3.0"


@dataclass(frozen=True)
class ReportMomentItem:
    round_number: int
    target_expression: str
    image_path: Path | None
    image_available: bool
    reason: str
    captured_at: datetime
    match_score: float | None


@dataclass(frozen=True)
class ReportRoundItem:
    round_id: UUID
    round_number: int
    target_expression: str
    detected_expression: str | None
    expression_match_score: float | None
    is_correct: bool
    result_status: str
    failure_reason: str
    reaction_time_seconds: float | None
    round_duration_seconds: float
    base_score: int
    speed_bonus: int
    streak_bonus: int
    total_score: int
    image_path: Path | None
    image_available: bool
    completed_at: datetime


@dataclass(frozen=True)
class PerformanceSummary:
    total_score: int
    success_rate: float | None
    correct_reactions: int
    incorrect_reactions: int
    timeout_count: int
    average_reaction_time: float | None
    fastest_reaction_time: float | None
    longest_streak: int
    completed_rounds: int
    total_rounds: int


@dataclass(frozen=True)
class ReportData:
    schema_version: str
    report_id: UUID
    report_kind: str
    session_id: UUID
    player_id: UUID
    player_name: str
    game_mode: str
    difficulty: str
    started_at: datetime
    completed_at: datetime
    capture_consent: bool
    summary: PerformanceSummary
    rounds: tuple[ReportRoundItem, ...] = field(default_factory=tuple)
    focus_round_number: int | None = None
    moments: tuple[ReportMomentItem, ...] = field(default_factory=tuple)
