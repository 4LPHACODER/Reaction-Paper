"""Tests for FSM transition rules."""

from __future__ import annotations

import pytest

from src.core.enums import GameState
from src.core.exceptions import InvalidStateTransitionError
from src.game.game_state import ALLOWED_TRANSITIONS, assert_transition, can_transition


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (GameState.IDLE, GameState.PLAYER_SETUP),
        (GameState.PLAYER_SETUP, GameState.CAMERA_CHECK),
        (GameState.CAMERA_CHECK, GameState.READY),
        (GameState.READY, GameState.COUNTDOWN),
        (GameState.COUNTDOWN, GameState.ROUND_ACTIVE),
        (GameState.ROUND_ACTIVE, GameState.ROUND_SUCCESS),
        (GameState.ROUND_ACTIVE, GameState.PAUSED),
        (GameState.PAUSED, GameState.COUNTDOWN),
        (GameState.PAUSED, GameState.ROUND_ACTIVE),
        (GameState.PAUSED, GameState.READY),
        (GameState.ROUND_SUCCESS, GameState.ROUND_TRANSITION),
        (GameState.ROUND_SUCCESS, GameState.READY),
        (GameState.ROUND_FAILED, GameState.READY),
        (GameState.ROUND_TRANSITION, GameState.ROUND_ACTIVE),
        (GameState.ROUND_TRANSITION, GameState.COUNTDOWN),
        (GameState.ROUND_TRANSITION, GameState.GAME_OVER),
        (GameState.ROUND_TRANSITION, GameState.READY),
        (GameState.GAME_OVER, GameState.PLAYER_SETUP),
        (GameState.GAME_OVER, GameState.READY),
    ],
)
def test_allowed_transitions(current: GameState, target: GameState) -> None:
    assert can_transition(current, target)
    assert_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (GameState.IDLE, GameState.ROUND_ACTIVE),
        (GameState.READY, GameState.GAME_OVER),
        (GameState.ROUND_ACTIVE, GameState.COUNTDOWN),
        (GameState.EXITED, GameState.IDLE),
    ],
)
def test_invalid_transitions_raise(current: GameState, target: GameState) -> None:
    assert not can_transition(current, target)
    with pytest.raises(InvalidStateTransitionError):
        assert_transition(current, target)


def test_exited_has_no_outgoing_transitions() -> None:
    assert ALLOWED_TRANSITIONS[GameState.EXITED] == frozenset()
