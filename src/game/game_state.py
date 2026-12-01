"""Game finite-state machine transition rules."""

from __future__ import annotations

from src.core.enums import GameState
from src.core.exceptions import InvalidStateTransitionError

ALLOWED_TRANSITIONS: dict[GameState, frozenset[GameState]] = {
    GameState.IDLE: frozenset({GameState.PLAYER_SETUP, GameState.EXITED}),
    GameState.PLAYER_SETUP: frozenset({GameState.CAMERA_CHECK, GameState.IDLE}),
    GameState.CAMERA_CHECK: frozenset({GameState.READY, GameState.ERROR, GameState.IDLE}),
    GameState.READY: frozenset({GameState.COUNTDOWN, GameState.IDLE}),
    GameState.COUNTDOWN: frozenset({GameState.ROUND_ACTIVE, GameState.IDLE, GameState.ERROR}),
    GameState.ROUND_ACTIVE: frozenset(
        {
            GameState.ROUND_SUCCESS,
            GameState.ROUND_FAILED,
            GameState.PAUSED,
            GameState.ERROR,
        }
    ),
    GameState.PAUSED: frozenset(
        {
            GameState.COUNTDOWN,
            GameState.ROUND_ACTIVE,
            GameState.READY,
            GameState.IDLE,
            GameState.ERROR,
        }
    ),
    GameState.ROUND_SUCCESS: frozenset({GameState.ROUND_TRANSITION, GameState.READY}),
    GameState.ROUND_FAILED: frozenset({GameState.ROUND_TRANSITION, GameState.READY}),
    GameState.ROUND_TRANSITION: frozenset(
        {GameState.ROUND_ACTIVE, GameState.COUNTDOWN, GameState.GAME_OVER, GameState.READY}
    ),
    GameState.GAME_OVER: frozenset({GameState.PLAYER_SETUP, GameState.IDLE, GameState.READY}),
    GameState.ERROR: frozenset({GameState.IDLE}),
    GameState.EXITED: frozenset(),
}


def can_transition(current: GameState, target: GameState) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, frozenset())


def assert_transition(current: GameState, target: GameState) -> None:
    if not can_transition(current, target):
        raise InvalidStateTransitionError(
            f"Invalid transition from {current.value} to {target.value}"
        )
