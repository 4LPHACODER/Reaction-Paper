"""Structured metadata for a single consented reaction capture."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path


class CaptureReason(str, Enum):
    ROUND_START = "round_start"
    PERIODIC = "periodic"
    EXPRESSION_CHANGE = "expression_change"
    FIRST_ATTEMPT = "first_attempt"
    PEAK_EXPRESSION = "peak_expression"
    SUCCESS = "success"
    FAILURE = "failure"
    TIMEOUT = "timeout"
    ROUND_END = "round_end"


@dataclass(frozen=True)
class ReactionMoment:
    """One saved JPEG plus capture context (immutable after write)."""

    path: Path
    reason: CaptureReason
    captured_at: datetime
    round_number: int
    target_expression: str
    match_score: float | None
    frame_id: int
    detected_expression: str | None = None


@dataclass(frozen=True)
class CaptureMomentRecord:
    """Serializable subset attached to ``RoundResult`` and reports."""

    path: Path
    reason: str
    captured_at: datetime
    match_score: float | None
    frame_id: int
    detected_expression: str | None = None

    @classmethod
    def from_moment(cls, moment: ReactionMoment) -> CaptureMomentRecord:
        return cls(
            path=moment.path,
            reason=moment.reason.value,
            captured_at=moment.captured_at,
            match_score=moment.match_score,
            frame_id=moment.frame_id,
            detected_expression=moment.detected_expression,
        )