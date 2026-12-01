"""Automatic and manual track-to-slot assignment."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from src.ai.tracked_face import TrackedFace
from src.core.enums import TrackingState
from src.core.exceptions import ReactionPaperError
from src.multiplayer.player_slot import AssignmentStatus, PlayerSlot


class PlayerAssignmentError(ReactionPaperError):
    """Raised when a track-slot assignment is invalid."""


_STABLE_STATES = frozenset({TrackingState.TRACKED, TrackingState.TENTATIVE, TrackingState.OCCLUDED})


@dataclass
class PlayerAssignment:
    """Assign spatial tracks to registered player slots."""

    mirror_preview: bool = True
    assignments_locked: bool = False
    min_stable_frames: int = 1

    def _track_sort_key(self, track: TrackedFace) -> float:
        cx = track.current_center[0]
        if self.mirror_preview:
            return -cx
        return cx

    def _eligible_tracks(self, tracks: tuple[TrackedFace, ...]) -> list[TrackedFace]:
        eligible: list[TrackedFace] = []
        for track in tracks:
            if (
                track.tracking_state not in _STABLE_STATES
                and track.tracking_state != TrackingState.NEW
            ):
                continue
            if track.current_observation is None:
                continue
            if track.consecutive_visible_frames < self.min_stable_frames:
                continue
            eligible.append(track)
        eligible.sort(key=self._track_sort_key)
        return eligible

    def auto_assign_left_to_right(
        self,
        slots: list[PlayerSlot],
        tracks: tuple[TrackedFace, ...],
    ) -> int:
        """Assign unassigned slots from display-left to slot order. Returns assignment count."""
        if self.assignments_locked:
            return 0

        in_use = {slot.assigned_track_id for slot in slots if slot.assigned_track_id is not None}
        eligible = [t for t in self._eligible_tracks(tracks) if t.track_id not in in_use]
        assigned = 0
        slot_idx = 0
        for track in eligible:
            while slot_idx < len(slots) and slots[slot_idx].assigned_track_id is not None:
                slot_idx += 1
            if slot_idx >= len(slots):
                break
            self._assign_internal(slots, slots[slot_idx], track.track_id, lock=False)
            track.assigned_slot_number = slots[slot_idx].slot_number
            track.assigned_player_id = slots[slot_idx].player_id
            assigned += 1
            slot_idx += 1
        return assigned

    def assign_track(
        self,
        slots: list[PlayerSlot],
        *,
        slot_number: int,
        track_id: UUID,
        tracks: tuple[TrackedFace, ...] | None = None,
    ) -> None:
        if self.assignments_locked:
            raise PlayerAssignmentError("Assignments are locked")
        slot = self._slot_by_number(slots, slot_number)
        self._clear_track_elsewhere(slots, track_id)
        track = self._find_track(tracks, track_id) if tracks else None
        if track is not None and track.tracking_state == TrackingState.REMOVED:
            raise PlayerAssignmentError("Cannot assign a removed track")
        self._assign_internal(slots, slot, track_id, lock=False)
        if track is not None:
            track.assigned_slot_number = slot.slot_number
            track.assigned_player_id = slot.player_id

    def swap_slots(self, slots: list[PlayerSlot], a: int, b: int) -> None:
        if self.assignments_locked:
            raise PlayerAssignmentError("Assignments are locked")
        sa = self._slot_by_number(slots, a)
        sb = self._slot_by_number(slots, b)
        sa.assigned_track_id, sb.assigned_track_id = sb.assigned_track_id, sa.assigned_track_id
        sa.assignment_status = (
            AssignmentStatus.ASSIGNED if sa.assigned_track_id else AssignmentStatus.UNASSIGNED
        )
        sb.assignment_status = (
            AssignmentStatus.ASSIGNED if sb.assigned_track_id else AssignmentStatus.UNASSIGNED
        )

    def clear_slot(self, slots: list[PlayerSlot], slot_number: int) -> None:
        if self.assignments_locked:
            raise PlayerAssignmentError("Assignments are locked")
        slot = self._slot_by_number(slots, slot_number)
        slot.assigned_track_id = None
        slot.assignment_status = AssignmentStatus.UNASSIGNED
        slot.tracking_status = TrackingState.NEW

    def lock_assignments(self, slots: list[PlayerSlot]) -> None:
        self.assignments_locked = True
        for slot in slots:
            if slot.assigned_track_id is not None:
                slot.assignment_status = AssignmentStatus.LOCKED

    def unlock_assignments(self, slots: list[PlayerSlot]) -> None:
        self.assignments_locked = False
        for slot in slots:
            if slot.assigned_track_id is not None:
                slot.assignment_status = AssignmentStatus.ASSIGNED

    def _assign_internal(
        self,
        slots: list[PlayerSlot],
        slot: PlayerSlot,
        track_id: UUID,
        *,
        lock: bool,
    ) -> None:
        self._clear_track_elsewhere(slots, track_id)
        slot.assigned_track_id = track_id
        slot.assignment_status = AssignmentStatus.LOCKED if lock else AssignmentStatus.ASSIGNED

    def _clear_track_elsewhere(self, slots: list[PlayerSlot], track_id: UUID) -> None:
        for other in slots:
            if other.assigned_track_id == track_id:
                other.assigned_track_id = None
                other.assignment_status = AssignmentStatus.UNASSIGNED

    @staticmethod
    def _slot_by_number(slots: list[PlayerSlot], slot_number: int) -> PlayerSlot:
        for slot in slots:
            if slot.slot_number == slot_number:
                return slot
        raise PlayerAssignmentError(f"Unknown slot {slot_number}")

    @staticmethod
    def _find_track(tracks: tuple[TrackedFace, ...] | None, track_id: UUID) -> TrackedFace | None:
        if tracks is None:
            return None
        for track in tracks:
            if track.track_id == track_id:
                return track
        return None
