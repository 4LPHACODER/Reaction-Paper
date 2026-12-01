"""Per-slot and session-wide readiness checks."""

from __future__ import annotations

from dataclasses import dataclass

from src.ai.detection_result import BoundingBox
from src.ai.track_association import bbox_iou
from src.ai.tracked_face import TrackedFace
from src.core.enums import ExpressionLabel, TrackingState
from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.player_slot import PlayerSlot


@dataclass(frozen=True)
class SlotReadinessResult:
    """Outcome of evaluating one player slot."""

    is_ready: bool
    ready_warning: str | None


def max_overlap_with_others(box: BoundingBox, others: tuple[BoundingBox, ...]) -> float:
    if not others:
        return 0.0
    return max(bbox_iou(box, other) for other in others)


def evaluate_slot_readiness(
    slot: PlayerSlot,
    track: TrackedFace | None,
    *,
    config: MultiplayerConfig,
    other_boxes: tuple[BoundingBox, ...],
    timestamp: float,
) -> SlotReadinessResult:
    """Evaluate readiness; mutates ``slot`` warning/ready flags and ``_ready_since``."""
    if slot.assigned_track_id is None:
        slot._ready_since = None
        slot.is_ready = False
        slot.ready_warning = "AWAITING ASSIGNMENT"
        return SlotReadinessResult(False, slot.ready_warning)

    if track is None or track.current_observation is None:
        slot._ready_since = None
        slot.is_ready = False
        slot.ready_warning = "FACE NOT DETECTED"
        return SlotReadinessResult(False, slot.ready_warning)

    if track.tracking_state in (TrackingState.LOST, TrackingState.REMOVED, TrackingState.AMBIGUOUS):
        slot._ready_since = None
        slot.is_ready = False
        slot.ready_warning = "UNSTABLE TRACK"
        return SlotReadinessResult(False, slot.ready_warning)

    if track.consecutive_visible_frames < config.tracking_min_stable_frames:
        slot._ready_since = None
        slot.is_ready = False
        slot.ready_warning = "STABILIZING"
        return SlotReadinessResult(False, slot.ready_warning)

    obs = track.current_observation
    min_dim = min(obs.face_width, obs.face_height)
    if min_dim < config.player_ready_min_face_size:
        slot._ready_since = None
        slot.is_ready = False
        slot.ready_warning = "MOVE CLOSER"
        return SlotReadinessResult(False, slot.ready_warning)

    box = obs.bounding_box
    if box is not None:
        overlap = max_overlap_with_others(box, other_boxes)
        if overlap > config.player_ready_max_face_overlap:
            slot._ready_since = None
            slot.is_ready = False
            slot.ready_warning = "TOO CLOSE TO ANOTHER PLAYER"
            return SlotReadinessResult(False, slot.ready_warning)

    if config.player_ready_require_neutral and slot.current_expression not in (
        ExpressionLabel.NEUTRAL,
        ExpressionLabel.NO_FACE,
        ExpressionLabel.UNKNOWN,
    ):
        slot._ready_since = None
        slot.is_ready = False
        slot.ready_warning = "RETURN TO NEUTRAL"
        return SlotReadinessResult(False, slot.ready_warning)

    if slot._ready_since is None:
        slot._ready_since = timestamp
    elapsed_ms = max(0.0, (timestamp - slot._ready_since) * 1000.0)
    if elapsed_ms < config.player_ready_hold_ms:
        slot.is_ready = False
        slot.ready_warning = "HOLD POSITION"
        return SlotReadinessResult(False, slot.ready_warning)

    slot.is_ready = True
    slot.ready_warning = None
    slot.last_detection_timestamp = timestamp
    slot.tracking_status = track.tracking_state
    return SlotReadinessResult(True, None)


def update_all_readiness(
    slots: list[PlayerSlot],
    tracks: tuple[TrackedFace, ...],
    *,
    config: MultiplayerConfig,
    timestamp: float,
) -> bool:
    """Evaluate every slot; return whether all registered slots are ready."""
    track_by_id = {t.track_id: t for t in tracks}
    boxes_by_slot: dict[int, BoundingBox] = {}
    for slot in slots:
        track = track_by_id.get(slot.assigned_track_id) if slot.assigned_track_id else None
        obs = track.current_observation if track else None
        if obs and obs.bounding_box is not None:
            boxes_by_slot[slot.slot_number] = obs.bounding_box

    for slot in slots:
        track = track_by_id.get(slot.assigned_track_id) if slot.assigned_track_id else None
        others = tuple(box for num, box in boxes_by_slot.items() if num != slot.slot_number)
        evaluate_slot_readiness(slot, track, config=config, other_boxes=others, timestamp=timestamp)

    ready = all(slot.is_ready for slot in slots)
    if config.require_all_players_visible and not ready:
        return False
    return ready and len(slots) > 0
