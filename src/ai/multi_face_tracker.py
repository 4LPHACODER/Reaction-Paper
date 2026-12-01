"""Spatial multi-face tracker with lifecycle states."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID, uuid4

from src.ai.face_observation import FaceObservation
from src.ai.track_association import assign_one_to_one, association_cost
from src.ai.tracked_face import TrackedFace
from src.core.enums import TrackingState


@dataclass
class MultiFaceTracker:
    """Associate face observations across frames using spatial matching only."""

    min_stable_frames: int = 5
    max_missed_frames: int = 15
    lost_timeout_s: float = 1.0
    max_center_distance: float = 0.15
    min_iou: float = 0.0
    iou_weight: float = 0.60
    distance_weight: float = 0.40
    ambiguity_margin: float = 0.10
    max_tracks: int = 4

    _tracks: dict[UUID, TrackedFace] = field(default_factory=dict, repr=False)
    _track_order: list[UUID] = field(default_factory=list, repr=False)
    _frame_index: int = field(default=0, repr=False)

    @property
    def tracks(self) -> tuple[TrackedFace, ...]:
        ordered = [self._tracks[tid] for tid in self._track_order if tid in self._tracks]
        return tuple(ordered)

    def active_tracks(self) -> tuple[TrackedFace, ...]:
        return tuple(
            track
            for track in self.tracks
            if track.tracking_state not in (TrackingState.REMOVED, TrackingState.LOST)
        )

    def reset(self) -> None:
        self._tracks.clear()
        self._track_order.clear()
        self._frame_index = 0

    def update(
        self,
        observations: tuple[FaceObservation, ...],
        timestamp: float,
    ) -> tuple[TrackedFace, ...]:
        self._frame_index += 1
        active = [
            track
            for track in self.tracks
            if track.tracking_state not in (TrackingState.REMOVED, TrackingState.LOST)
        ]

        if not active and not observations:
            return self.tracks

        cost_matrix: list[list[float]] = []
        for track in active:
            row: list[float] = []
            prev_box = track.current_bounding_box or track.previous_bounding_box
            for obs in observations:
                row.append(
                    association_cost(
                        prev_box,
                        obs.bounding_box,
                        iou_weight=self.iou_weight,
                        distance_weight=self.distance_weight,
                        max_center_distance=self.max_center_distance,
                        min_iou=self.min_iou,
                    )
                )
            cost_matrix.append(row)

        assignment = assign_one_to_one(cost_matrix, ambiguity_margin=self.ambiguity_margin)
        matched_tracks: set[int] = set()
        matched_obs: set[int] = set()

        for track_idx, obs_idx in assignment.pairs:
            track = active[track_idx]
            obs = observations[obs_idx]
            cost = cost_matrix[track_idx][obs_idx]
            track.apply_observation(obs, association_cost=cost, timestamp=timestamp)
            matched_tracks.add(track_idx)
            matched_obs.add(obs_idx)
            if assignment.is_ambiguous:
                track.tracking_state = TrackingState.AMBIGUOUS
            elif track.consecutive_visible_frames >= self.min_stable_frames:
                track.tracking_state = TrackingState.TRACKED
            elif track.tracking_state == TrackingState.NEW:
                track.tracking_state = TrackingState.TENTATIVE
            else:
                track.tracking_state = TrackingState.TENTATIVE

        for idx, track in enumerate(active):
            if idx in matched_tracks:
                continue
            track.mark_missed(timestamp)
            if track.tracking_state in (
                TrackingState.AMBIGUOUS,
                TrackingState.REASSIGNMENT_REQUIRED,
            ):
                continue
            if (
                track.missed_frames >= self.max_missed_frames
                or track.occluded_since is not None
                and (timestamp - track.occluded_since) >= self.lost_timeout_s
            ):
                track.tracking_state = TrackingState.LOST
            elif track.missed_frames > 0:
                track.tracking_state = TrackingState.OCCLUDED

        if assignment.is_ambiguous:
            for idx, track in enumerate(active):
                if (
                    idx in matched_tracks
                    and track.tracking_state == TrackingState.AMBIGUOUS
                    and track.assigned_slot_number is not None
                ):
                    track.tracking_state = TrackingState.REASSIGNMENT_REQUIRED

        for obs_idx, obs in enumerate(observations):
            if obs_idx in matched_obs:
                continue
            if len(self._track_order) >= self.max_tracks:
                continue
            track_id = uuid4()
            track = TrackedFace(
                track_id=track_id,
                tracking_state=TrackingState.NEW,
                first_seen_at=timestamp,
                last_seen_at=timestamp,
            )
            track.apply_observation(obs, association_cost=0.0, timestamp=timestamp)
            track.tracking_state = TrackingState.TENTATIVE
            self._tracks[track_id] = track
            self._track_order.append(track_id)

        self._prune_removed()
        return self.tracks

    def _prune_removed(self) -> None:
        for track in self.tracks:
            if track.tracking_state == TrackingState.LOST:
                track.tracking_state = TrackingState.REMOVED
