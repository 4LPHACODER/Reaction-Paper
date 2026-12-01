"""Tests for multiplayer session creation and state machine."""

from __future__ import annotations

import pytest

from config.settings import Settings
from src.core.exceptions import InvalidStateTransitionError, PlayerNameError
from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.multiplayer_session import MultiplayerSession, PlayerRegistration
from src.multiplayer.multiplayer_state import MultiplayerState, assert_transition


def _config() -> MultiplayerConfig:
    return MultiplayerConfig.from_settings(Settings())


def test_create_session_from_registrations() -> None:
    regs = [
        PlayerRegistration("Alice", capture_consent=True),
        PlayerRegistration("Bob", capture_consent=False),
    ]
    session = MultiplayerSession.create_from_registrations(regs, _config())
    assert len(session.slots) == 2
    assert session.slots[0].player_name == "Alice"
    assert session.slots[0].capture_consent is True
    assert session.state == MultiplayerState.PLAYER_SETUP


def test_reject_duplicate_names() -> None:
    regs = [PlayerRegistration("Same"), PlayerRegistration("same")]
    with pytest.raises(PlayerNameError):
        MultiplayerSession.create_from_registrations(regs, _config())


def test_valid_state_transitions() -> None:
    session = MultiplayerSession.create_from_registrations(
        [PlayerRegistration("A"), PlayerRegistration("B")],
        _config(),
    )
    session.transition(MultiplayerState.CAMERA_INITIALIZING)
    session.transition(MultiplayerState.WAITING_FOR_PLAYERS)
    session.transition(MultiplayerState.ASSIGNING_PLAYERS)
    assert session.state == MultiplayerState.ASSIGNING_PLAYERS


def test_invalid_transition_raises() -> None:
    with pytest.raises(InvalidStateTransitionError):
        assert_transition(MultiplayerState.IDLE, MultiplayerState.READY)
