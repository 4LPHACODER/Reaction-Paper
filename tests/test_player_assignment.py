"""Tests for automatic and manual player-track assignment."""

from __future__ import annotations

from uuid import uuid4

import pytest

from src.ai.detection_result import LandmarkPoint
from src.ai.face_observation import FaceObservation
from src.ai.tracked_face import TrackedFace
from src.core.enums import TrackingState
from src.multiplayer.player_assignment import PlayerAssignment, PlayerAssignmentError
from src.multiplayer.player_slot import AssignmentStatus, PlayerSlot


def _lm(x_min: float, x_max: float) -> tuple[LandmarkPoint, ...]:
    return (
        LandmarkPoint(x_min, 0.2),
        LandmarkPoint(x_max, 0.8),
        LandmarkPoint((x_min + x_max) / 2, 0.5),
    )


def _obs(x_min: float, x_max: float) -> FaceObservation:
    return FaceObservation.from_landmarks(
        landmarks=_lm(x_min, x_max),
        frame_id=1,
        timestamp=0.0,
    )


def _track(x_min: float, x_max: float, *, stable: int = 5) -> TrackedFace:
    obs = _obs(x_min, x_max)
    tid = uuid4()
    return TrackedFace(
        track_id=tid,
        tracking_state=TrackingState.TRACKED,
        current_observation=obs,
        current_bounding_box=obs.bounding_box,
        current_center=(obs.center_x, obs.center_y),
        consecutive_visible_frames=stable,
        last_seen_at=0.0,
    )


def _slots(n: int) -> list[PlayerSlot]:
    return [
        PlayerSlot(slot_number=i, player_id=uuid4(), player_name=f"P{i}", display_color="#000")
        for i in range(1, n + 1)
    ]


def test_auto_assign_two_players_mirrored() -> None:
    left = _track(0.05, 0.25)
    right = _track(0.65, 0.85)
    slots = _slots(2)
    assignment = PlayerAssignment(mirror_preview=True, min_stable_frames=1)
    assignment.auto_assign_left_to_right(slots, (left, right))
    assert slots[0].assigned_track_id == right.track_id
    assert slots[1].assigned_track_id == left.track_id


def test_auto_assign_two_players_not_mirrored() -> None:
    left = _track(0.05, 0.25)
    right = _track(0.65, 0.85)
    slots = _slots(2)
    assignment = PlayerAssignment(mirror_preview=False, min_stable_frames=1)
    assignment.auto_assign_left_to_right(slots, (left, right))
    assert slots[0].assigned_track_id == left.track_id
    assert slots[1].assigned_track_id == right.track_id


def test_auto_assign_three_and_four_faces() -> None:
    faces = [_track(0.1 + i * 0.2, 0.15 + i * 0.2) for i in range(4)]
    slots = _slots(3)
    assignment = PlayerAssignment(mirror_preview=False, min_stable_frames=1)
    count = assignment.auto_assign_left_to_right(slots, tuple(faces))
    assert count == 3
    slots4 = _slots(4)
    count4 = assignment.auto_assign_left_to_right(slots4, tuple(faces))
    assert count4 == 4


def test_manual_assign_swap_clear() -> None:
    a = _track(0.1, 0.2)
    b = _track(0.5, 0.6)
    slots = _slots(2)
    assignment = PlayerAssignment(min_stable_frames=1)
    assignment.assign_track(slots, slot_number=1, track_id=a.track_id, tracks=(a, b))
    assignment.assign_track(slots, slot_number=2, track_id=b.track_id, tracks=(a, b))
    assignment.swap_slots(slots, 1, 2)
    assert slots[0].assigned_track_id == b.track_id
    assert slots[1].assigned_track_id == a.track_id
    assignment.clear_slot(slots, 1)
    assert slots[0].assigned_track_id is None


def test_lock_prevents_changes() -> None:
    track = _track(0.2, 0.3)
    slots = _slots(1)
    assignment = PlayerAssignment(min_stable_frames=1)
    assignment.assign_track(slots, slot_number=1, track_id=track.track_id, tracks=(track,))
    assignment.lock_assignments(slots)
    assert slots[0].assignment_status == AssignmentStatus.LOCKED
    with pytest.raises(PlayerAssignmentError):
        assignment.assign_track(slots, slot_number=1, track_id=uuid4(), tracks=())
    assert assignment.auto_assign_left_to_right(slots, (track,)) == 0


def test_prevent_duplicate_track_assignment() -> None:
    track = _track(0.3, 0.4)
    slots = _slots(2)
    assignment = PlayerAssignment(min_stable_frames=1)
    assignment.assign_track(slots, slot_number=1, track_id=track.track_id, tracks=(track,))
    assignment.assign_track(slots, slot_number=2, track_id=track.track_id, tracks=(track,))
    assert slots[0].assigned_track_id is None
    assert slots[1].assigned_track_id == track.track_id
