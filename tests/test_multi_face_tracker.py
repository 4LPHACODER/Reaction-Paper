"""Unit tests for multi-face spatial tracking."""

from __future__ import annotations

from src.ai.detection_result import LandmarkPoint
from src.ai.face_observation import FaceObservation
from src.ai.multi_face_tracker import MultiFaceTracker
from src.core.enums import TrackingState


def _lm_box(x_min: float, y_min: float, x_max: float, y_max: float) -> tuple[LandmarkPoint, ...]:
    return (
        LandmarkPoint(x_min, y_min),
        LandmarkPoint(x_max, y_max),
        LandmarkPoint((x_min + x_max) / 2, (y_min + y_max) / 2),
    )


def _obs(
    x_min: float,
    y_min: float,
    x_max: float,
    y_max: float,
    *,
    timestamp: float,
    frame_id: int,
) -> FaceObservation:
    return FaceObservation.from_landmarks(
        landmarks=_lm_box(x_min, y_min, x_max, y_max),
        blendshapes={"jawOpen": 0.1},
        frame_id=frame_id,
        timestamp=timestamp,
    )


def test_new_track_becomes_tracked_after_stable_frames() -> None:
    tracker = MultiFaceTracker(min_stable_frames=3, max_missed_frames=5, lost_timeout_s=2.0)
    box = _obs(0.3, 0.3, 0.5, 0.5, timestamp=0.0, frame_id=1)
    tracker.update((box,), 0.0)
    for i in range(1, 4):
        shifted = _obs(
            0.3 + i * 0.001, 0.3, 0.5 + i * 0.001, 0.5, timestamp=float(i) * 0.1, frame_id=i + 1
        )
        tracker.update((shifted,), float(i) * 0.1)
    track = tracker.tracks[0]
    assert track.tracking_state == TrackingState.TRACKED
    assert track.consecutive_visible_frames >= 3


def test_missed_observations_mark_occluded_then_lost() -> None:
    tracker = MultiFaceTracker(
        min_stable_frames=1,
        max_missed_frames=2,
        lost_timeout_s=0.05,
    )
    face = _obs(0.2, 0.2, 0.4, 0.4, timestamp=0.0, frame_id=1)
    tracker.update((face,), 0.0)
    tracker.update((), 0.02)
    assert tracker.tracks[0].tracking_state == TrackingState.OCCLUDED
    tracker.update((), 0.10)
    assert tracker.tracks[0].tracking_state in (TrackingState.LOST, TrackingState.REMOVED)


def test_two_faces_create_two_tracks() -> None:
    tracker = MultiFaceTracker(min_stable_frames=1)
    left = _obs(0.1, 0.2, 0.3, 0.5, timestamp=0.0, frame_id=1)
    right = _obs(0.6, 0.2, 0.8, 0.5, timestamp=0.0, frame_id=1)
    tracker.update((left, right), 0.0)
    assert len(tracker.active_tracks()) == 2
    assert tracker.tracks[0].current_bounding_box is not None
    assert tracker.tracks[1].current_bounding_box is not None
    assert tracker.tracks[0].current_center[0] < tracker.tracks[1].current_center[0]


def test_track_preserves_bbox_centers() -> None:
    tracker = MultiFaceTracker(min_stable_frames=1)
    first = _obs(0.25, 0.25, 0.45, 0.55, timestamp=0.0, frame_id=1)
    tracker.update((first,), 0.0)
    second = _obs(0.27, 0.27, 0.47, 0.57, timestamp=0.1, frame_id=2)
    tracker.update((second,), 0.1)
    track = tracker.tracks[0]
    assert track.previous_bounding_box is not None
    assert track.current_bounding_box is not None
    assert track.estimated_velocity[0] != 0.0 or track.estimated_velocity[1] != 0.0
