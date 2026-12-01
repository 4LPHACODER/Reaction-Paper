"""Per-frame face observation model for multi-face detection (Phase 4)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID, uuid4

from src.ai.detection_result import BoundingBox, LandmarkPoint


def _bbox_from_landmarks(landmarks: tuple[LandmarkPoint, ...]) -> BoundingBox | None:
    if not landmarks:
        return None
    xs = [lm.x for lm in landmarks]
    ys = [lm.y for lm in landmarks]
    return BoundingBox(
        x_min=max(0.0, min(xs)),
        y_min=max(0.0, min(ys)),
        x_max=min(1.0, max(xs)),
        y_max=min(1.0, max(ys)),
    )


def _bbox_metrics(box: BoundingBox | None) -> tuple[float, float, float, float, float]:
    if box is None:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    width = max(0.0, box.x_max - box.x_min)
    height = max(0.0, box.y_max - box.y_min)
    center_x = (box.x_min + box.x_max) / 2.0
    center_y = (box.y_min + box.y_max) / 2.0
    area = width * height
    return center_x, center_y, width, height, area


@dataclass(frozen=True)
class FaceObservation:
    """Single face detected in one frame (not a persistent player identity)."""

    observation_id: UUID
    frame_id: int
    timestamp: float
    landmarks: tuple[LandmarkPoint, ...]
    blendshapes: dict[str, float]
    bounding_box: BoundingBox | None
    center_x: float
    center_y: float
    face_width: float
    face_height: float
    face_area: float
    expression_features: dict[str, float] = field(default_factory=dict)

    @classmethod
    def from_landmarks(
        cls,
        *,
        landmarks: tuple[LandmarkPoint, ...],
        blendshapes: dict[str, float] | None = None,
        frame_id: int,
        timestamp: float,
        observation_id: UUID | None = None,
        expression_features: dict[str, float] | None = None,
    ) -> FaceObservation:
        box = _bbox_from_landmarks(landmarks)
        center_x, center_y, face_width, face_height, face_area = _bbox_metrics(box)
        shapes = dict(blendshapes or {})
        features = dict(expression_features) if expression_features is not None else dict(shapes)
        return cls(
            observation_id=observation_id or uuid4(),
            frame_id=frame_id,
            timestamp=timestamp,
            landmarks=landmarks,
            blendshapes=shapes,
            bounding_box=box,
            center_x=center_x,
            center_y=center_y,
            face_width=face_width,
            face_height=face_height,
            face_area=face_area,
            expression_features=features,
        )

    def debug_summary(self) -> dict[str, Any]:
        return {
            "observation_id": str(self.observation_id),
            "frame_id": self.frame_id,
            "center": (self.center_x, self.center_y),
            "face_area": self.face_area,
        }
