"""Tracked face model for session-scoped spatial tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from src.ai.detection_result import BoundingBox
from src.ai.face_observation import FaceObservation
from src.core.enums import TrackingState


@dataclass
class TrackedFace:
    """Temporary spatial track across consecutive frames."""

    track_id: UUID
    tracking_state: TrackingState = TrackingState.NEW
    current_observation: FaceObservation | None = None
    previous_bounding_box: BoundingBox | None = None
    current_bounding_box: BoundingBox | None = None
    previous_center: tuple[float, float] = (0.0, 0.0)
    current_center: tuple[float, float] = (0.0, 0.0)
    estimated_velocity: tuple[float, float] = (0.0, 0.0)
    first_seen_at: float = 0.0
    last_seen_at: float = 0.0
    consecutive_visible_frames: int = 0
    missed_frames: int = 0
    association_cost: float = 0.0
    assigned_player_id: UUID | None = None
    assigned_slot_number: int | None = None
    _occluded_since: float | None = field(default=None, repr=False)

    def apply_observation(
        self,
        observation: FaceObservation,
        *,
        association_cost: float,
        timestamp: float,
    ) -> None:
        prev_box = self.current_bounding_box
        prev_center = self.current_center
        prev_ts = self.last_seen_at

        self.current_observation = observation
        self.previous_bounding_box = prev_box
        self.current_bounding_box = observation.bounding_box
        self.previous_center = prev_center
        self.current_center = (observation.center_x, observation.center_y)
        self.association_cost = association_cost
        self.last_seen_at = timestamp
        self.missed_frames = 0
        self._occluded_since = None
        self.consecutive_visible_frames += 1

        if self.first_seen_at <= 0.0:
            self.first_seen_at = timestamp

        dt = timestamp - prev_ts
        if dt > 0.0 and prev_box is not None:
            vx = (self.current_center[0] - prev_center[0]) / dt
            vy = (self.current_center[1] - prev_center[1]) / dt
            self.estimated_velocity = (vx, vy)

    def mark_missed(self, timestamp: float) -> None:
        self.current_observation = None
        self.missed_frames += 1
        self.consecutive_visible_frames = 0
        if self._occluded_since is None:
            self._occluded_since = timestamp

    @property
    def occluded_since(self) -> float | None:
        return self._occluded_since
