"""Multiplayer lobby and detection-test finite-state machine."""

from __future__ import annotations

from enum import Enum

from src.core.exceptions import InvalidStateTransitionError


class MultiplayerState(str, Enum):
    """Local multiplayer session lifecycle states (Phase 4)."""

    IDLE = "idle"
    PLAYER_SETUP = "player_setup"
    CAMERA_INITIALIZING = "camera_initializing"
    WAITING_FOR_PLAYERS = "waiting_for_players"
    ASSIGNING_PLAYERS = "assigning_players"
    CALIBRATING = "calibrating"
    READY = "ready"
    DETECTION_TEST = "detection_test"
    REASSIGNMENT_REQUIRED = "reassignment_required"
    PAUSED = "paused"
    EXITED = "exited"
    ERROR = "error"


ALLOWED_TRANSITIONS: dict[MultiplayerState, frozenset[MultiplayerState]] = {
    MultiplayerState.IDLE: frozenset({MultiplayerState.PLAYER_SETUP, MultiplayerState.EXITED}),
    MultiplayerState.PLAYER_SETUP: frozenset(
        {MultiplayerState.CAMERA_INITIALIZING, MultiplayerState.IDLE}
    ),
    MultiplayerState.CAMERA_INITIALIZING: frozenset(
        {
            MultiplayerState.WAITING_FOR_PLAYERS,
            MultiplayerState.ERROR,
            MultiplayerState.IDLE,
        }
    ),
    MultiplayerState.WAITING_FOR_PLAYERS: frozenset(
        {
            MultiplayerState.ASSIGNING_PLAYERS,
            MultiplayerState.ERROR,
            MultiplayerState.IDLE,
        }
    ),
    MultiplayerState.ASSIGNING_PLAYERS: frozenset(
        {
            MultiplayerState.CALIBRATING,
            MultiplayerState.REASSIGNMENT_REQUIRED,
            MultiplayerState.ERROR,
            MultiplayerState.IDLE,
        }
    ),
    MultiplayerState.CALIBRATING: frozenset(
        {
            MultiplayerState.READY,
            MultiplayerState.ASSIGNING_PLAYERS,
            MultiplayerState.REASSIGNMENT_REQUIRED,
            MultiplayerState.ERROR,
            MultiplayerState.IDLE,
        }
    ),
    MultiplayerState.READY: frozenset(
        {
            MultiplayerState.DETECTION_TEST,
            MultiplayerState.CALIBRATING,
            MultiplayerState.PAUSED,
            MultiplayerState.IDLE,
        }
    ),
    MultiplayerState.DETECTION_TEST: frozenset(
        {
            MultiplayerState.PAUSED,
            MultiplayerState.READY,
            MultiplayerState.REASSIGNMENT_REQUIRED,
            MultiplayerState.EXITED,
            MultiplayerState.IDLE,
        }
    ),
    MultiplayerState.REASSIGNMENT_REQUIRED: frozenset(
        {
            MultiplayerState.ASSIGNING_PLAYERS,
            MultiplayerState.IDLE,
        }
    ),
    MultiplayerState.PAUSED: frozenset(
        {
            MultiplayerState.READY,
            MultiplayerState.DETECTION_TEST,
            MultiplayerState.IDLE,
        }
    ),
    MultiplayerState.ERROR: frozenset({MultiplayerState.IDLE}),
    MultiplayerState.EXITED: frozenset(),
}


def can_transition(current: MultiplayerState, target: MultiplayerState) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, frozenset())


def assert_transition(current: MultiplayerState, target: MultiplayerState) -> None:
    if not can_transition(current, target):
        raise InvalidStateTransitionError(
            f"Invalid multiplayer transition from {current.value} to {target.value}"
        )
