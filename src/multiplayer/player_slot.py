"""Registered player slot state for local multiplayer."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID

from src.core.enums import ExpressionLabel, TrackingState, ValidationStatus


class AssignmentStatus(str, Enum):
    """Whether a slot is linked to a spatial track."""

    UNASSIGNED = "unassigned"
    ASSIGNED = "assigned"
    LOCKED = "locked"
    AMBIGUOUS = "ambiguous"


@dataclass
class PlayerSlot:
    """One registered player position in a multiplayer session."""

    slot_number: int
    player_id: UUID
    player_name: str
    display_color: str
    assigned_track_id: UUID | None = None
    assignment_status: AssignmentStatus = AssignmentStatus.UNASSIGNED
    tracking_status: TrackingState = TrackingState.NEW
    is_ready: bool = False
    capture_consent: bool = False
    current_expression: ExpressionLabel = ExpressionLabel.NO_FACE
    expression_match_score: float = 0.0
    validation_status: ValidationStatus = ValidationStatus.IDLE
    hold_duration_ms: float = 0.0
    last_detection_timestamp: float = 0.0
    ready_warning: str | None = None
    _ready_since: float | None = field(default=None, repr=False)
