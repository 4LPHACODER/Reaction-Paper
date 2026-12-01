"""Per-player detection snapshot for multiplayer frames."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from src.ai.detection_result import BoundingBox
from src.core.enums import ExpressionLabel, TrackingState, ValidationStatus


@dataclass(frozen=True)
class PlayerDetectionResult:
    """One registered player's AI state for a single frame."""

    session_id: UUID
    player_id: UUID
    player_name: str
    slot_number: int
    track_id: UUID | None
    frame_id: int
    timestamp: float
    face_detected: bool
    tracking_state: TrackingState
    bounding_box: BoundingBox | None = None
    target_expression: ExpressionLabel | None = None
    detected_expression: ExpressionLabel = ExpressionLabel.NO_FACE
    expression_scores: dict[str, float] = field(default_factory=dict)
    match_score: float = 0.0
    validation_status: ValidationStatus = ValidationStatus.IDLE
    hold_duration_ms: float = 0.0
    is_ready: bool = False
    capture_consent: bool = False
    debug: dict[str, Any] = field(default_factory=dict)
