"""Tests for multiplayer fair-play gates."""

from __future__ import annotations

from src.core.enums import ValidationStatus
from src.multiplayer.multiplayer_fair_play import evaluate_scoring_gate, neutral_reset_flags
from src.multiplayer.multiplayer_game_state import MultiplayerGameState


def test_blocks_scoring_before_go_and_after_timeout() -> None:
    before_go = evaluate_scoring_gate(
        game_state=MultiplayerGameState.ROUND_ACTIVE,
        validation_armed=False,
        round_timed_out=False,
        paused=False,
        ambiguous=False,
        validation_status=ValidationStatus.CORRECT,
    )
    assert before_go.allow_scoring is False

    after_timeout = evaluate_scoring_gate(
        game_state=MultiplayerGameState.ROUND_ACTIVE,
        validation_armed=True,
        round_timed_out=True,
        paused=False,
        ambiguous=False,
        validation_status=ValidationStatus.CORRECT,
    )
    assert after_timeout.allow_scoring is False


def test_neutral_reset_flags() -> None:
    armed = neutral_reset_flags(
        require_neutral_reset=True,
        validation_armed=False,
        neutral_hold_started=0.0,
        now=0.6,
        hold_ms=500,
    )
    assert armed.armed is True
    assert armed.hold_progress_ms == 600.0
