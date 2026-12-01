"""Competitive multiplayer gameplay finite-state machine."""

from __future__ import annotations

from enum import Enum

from src.core.exceptions import InvalidStateTransitionError


class MultiplayerGameState(str, Enum):
    """Authoritative multiplayer match lifecycle (Phase 5)."""

    IDLE = "idle"
    MATCH_SETUP = "match_setup"
    READY = "ready"
    COUNTDOWN = "countdown"
    ROUND_ACTIVE = "round_active"
    ROUND_FINALIZING = "round_finalizing"
    RESULTS_READY = "results_ready"
    ROUND_TRANSITION = "round_transition"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    ERROR = "error"


ALLOWED_TRANSITIONS: dict[MultiplayerGameState, frozenset[MultiplayerGameState]] = {
    MultiplayerGameState.IDLE: frozenset({MultiplayerGameState.MATCH_SETUP}),
    MultiplayerGameState.MATCH_SETUP: frozenset(
        {MultiplayerGameState.READY, MultiplayerGameState.IDLE}
    ),
    MultiplayerGameState.READY: frozenset(
        {MultiplayerGameState.COUNTDOWN, MultiplayerGameState.ROUND_ACTIVE, MultiplayerGameState.IDLE}
    ),
    MultiplayerGameState.COUNTDOWN: frozenset(
        {
            MultiplayerGameState.ROUND_ACTIVE,
            MultiplayerGameState.PAUSED,
            MultiplayerGameState.ERROR,
            MultiplayerGameState.IDLE,
        }
    ),
    MultiplayerGameState.ROUND_ACTIVE: frozenset(
        {
            MultiplayerGameState.ROUND_FINALIZING,
            MultiplayerGameState.ROUND_TRANSITION,
            MultiplayerGameState.PAUSED,
            MultiplayerGameState.ERROR,
        }
    ),
    MultiplayerGameState.ROUND_FINALIZING: frozenset({MultiplayerGameState.RESULTS_READY}),
    MultiplayerGameState.RESULTS_READY: frozenset({MultiplayerGameState.ROUND_TRANSITION}),
    MultiplayerGameState.ROUND_TRANSITION: frozenset(
        {
            MultiplayerGameState.COUNTDOWN,
            MultiplayerGameState.ROUND_ACTIVE,
            MultiplayerGameState.GAME_OVER,
        }
    ),
    MultiplayerGameState.PAUSED: frozenset(
        {
            MultiplayerGameState.COUNTDOWN,
            MultiplayerGameState.ROUND_ACTIVE,
            MultiplayerGameState.READY,
            MultiplayerGameState.IDLE,
            MultiplayerGameState.ERROR,
        }
    ),
    MultiplayerGameState.GAME_OVER: frozenset(
        {MultiplayerGameState.MATCH_SETUP, MultiplayerGameState.IDLE}
    ),
    MultiplayerGameState.ERROR: frozenset({MultiplayerGameState.IDLE}),
}


def can_transition(current: MultiplayerGameState, target: MultiplayerGameState) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, frozenset())


def assert_transition(current: MultiplayerGameState, target: MultiplayerGameState) -> None:
    if not can_transition(current, target):
        raise InvalidStateTransitionError(
            f"Invalid multiplayer game transition from {current.value} to {target.value}"
        )
