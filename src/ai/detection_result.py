"""Structured detection result model for Phase 1 (extensible for Phase 4)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.core.enums import ExpressionLabel, TrackingStatus, ValidationStatus


@dataclass(frozen=True)
class BoundingBox:
    """Axis-aligned face bounding box in normalized image coordinates [0, 1]."""

    x_min: float
    y_min: float
    x_max: float
    y_max: float

    def to_pixel(self, width: int, height: int) -> tuple[int, int, int, int]:
        return (
            int(self.x_min * width),
            int(self.y_min * height),
            int(self.x_max * width),
            int(self.y_max * height),
        )


@dataclass(frozen=True)
class LandmarkPoint:
    """Normalized 3D facial landmark."""

    x: float
    y: float
    z: float = 0.0


@dataclass(frozen=True)
class DetectionResult:
    """Single-frame AI detection and validation snapshot.

    Phase 4 can extend this with a list of per-player results without changing
    the core AI scoring modules.
    """

    timestamp: float
    face_detected: bool
    face_count: int
    tracking_status: TrackingStatus
    bounding_box: BoundingBox | None = None
    landmarks: tuple[LandmarkPoint, ...] = ()
    blendshapes: dict[str, float] = field(default_factory=dict)
    detected_expression: ExpressionLabel = ExpressionLabel.NO_FACE
    expression_scores: dict[str, float] = field(default_factory=dict)
    match_score: float = 0.0
    target_expression: ExpressionLabel | None = None
    validation_status: ValidationStatus = ValidationStatus.IDLE
    hold_duration_ms: float = 0.0
    hold_progress: float = 0.0
    inference_time_ms: float = 0.0
    processing_fps: float = 0.0
    is_stable: bool = False
    debug: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def empty(
        cls,
        *,
        timestamp: float,
        target_expression: ExpressionLabel | None = None,
        tracking_status: TrackingStatus = TrackingStatus.SEARCHING,
        validation_status: ValidationStatus = ValidationStatus.NO_FACE,
        processing_fps: float = 0.0,
        inference_time_ms: float = 0.0,
    ) -> DetectionResult:
        return cls(
            timestamp=timestamp,
            face_detected=False,
            face_count=0,
            tracking_status=tracking_status,
            detected_expression=ExpressionLabel.NO_FACE,
            target_expression=target_expression,
            validation_status=validation_status,
            processing_fps=processing_fps,
            inference_time_ms=inference_time_ms,
        )
