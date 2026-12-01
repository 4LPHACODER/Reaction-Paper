"""Tests for multiplayer readiness evaluation."""

from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

from config.settings import Settings
from src.ai.detection_result import BoundingBox, LandmarkPoint
from src.ai.face_observation import FaceObservation
from src.ai.tracked_face import TrackedFace
from src.core.enums import TrackingState
from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.player_readiness import evaluate_slot_readiness, update_all_readiness
from src.multiplayer.player_slot import PlayerSlot


def _config(**overrides) -> MultiplayerConfig:
    base = MultiplayerConfig.from_settings(Settings())
    return replace(base, player_ready_hold_ms=0, tracking_min_stable_frames=1, **overrides)


def _large_obs() -> FaceObservation:
    return FaceObservation.from_landmarks(
        landmarks=(
            LandmarkPoint(0.2, 0.2),
            LandmarkPoint(0.5, 0.5),
            LandmarkPoint(0.35, 0.35),
        ),
        frame_id=1,
        timestamp=0.0,
    )


def _tracked(obs: FaceObservation, *, frames: int = 3) -> TrackedFace:
    return TrackedFace(
        track_id=uuid4(),
        tracking_state=TrackingState.TRACKED,
        current_observation=obs,
        current_bounding_box=obs.bounding_box,
        consecutive_visible_frames=frames,
    )


def test_ready_when_stable_large_face() -> None:
    slot = PlayerSlot(1, uuid4(), "A", "#111", assigned_track_id=uuid4())
    track = _tracked(_large_obs())
    slot.assigned_track_id = track.track_id
    result = evaluate_slot_readiness(
        slot,
        track,
        config=_config(),
        other_boxes=(),
        timestamp=1.0,
    )
    assert result.is_ready
    assert slot.is_ready


def test_move_closer_warning() -> None:
    slot = PlayerSlot(1, uuid4(), "A", "#111", assigned_track_id=uuid4())
    tiny = FaceObservation.from_landmarks(
        landmarks=(
            LandmarkPoint(0.45, 0.45),
            LandmarkPoint(0.46, 0.46),
            LandmarkPoint(0.455, 0.455),
        ),
        frame_id=1,
        timestamp=0.0,
    )
    track = _tracked(tiny)
    slot.assigned_track_id = track.track_id
    result = evaluate_slot_readiness(
        slot,
        track,
        config=_config(player_ready_min_face_size=0.08),
        other_boxes=(),
        timestamp=0.0,
    )
    assert not result.is_ready
    assert result.ready_warning == "MOVE CLOSER"


def test_overlap_blocks_ready() -> None:
    slot = PlayerSlot(1, uuid4(), "A", "#111", assigned_track_id=uuid4())
    obs = _large_obs()
    track = _tracked(obs)
    slot.assigned_track_id = track.track_id
    other = BoundingBox(0.2, 0.2, 0.5, 0.5)
    result = evaluate_slot_readiness(
        slot,
        track,
        config=_config(player_ready_max_face_overlap=0.01),
        other_boxes=(other,),
        timestamp=1.0,
    )
    assert not result.is_ready
    assert "CLOSE" in (result.ready_warning or "")


def test_all_ready_aggregate() -> None:
    config = _config()
    slots = [
        PlayerSlot(1, uuid4(), "A", "#1", assigned_track_id=uuid4()),
        PlayerSlot(2, uuid4(), "B", "#2", assigned_track_id=uuid4()),
    ]
    tracks = []
    for slot in slots:
        offset = 0.45 * (slot.slot_number - 1)
        obs = FaceObservation.from_landmarks(
            landmarks=(
                LandmarkPoint(offset + 0.05, 0.2),
                LandmarkPoint(offset + 0.25, 0.6),
                LandmarkPoint(offset + 0.15, 0.4),
            ),
            frame_id=1,
            timestamp=0.0,
        )
        t = _tracked(obs)
        slot.assigned_track_id = t.track_id
        tracks.append(t)
    assert update_all_readiness(slots, tuple(tracks), config=config, timestamp=2.0)
