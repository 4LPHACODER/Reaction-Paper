"""Fair-play gates for competitive multiplayer scoring."""

from __future__ import annotations

from dataclasses import dataclass

from src.core.enums import ValidationStatus
from src.multiplayer.multiplayer_game_state import MultiplayerGameState


@dataclass(frozen=True)
class FairPlayDecision:
    """Whether detections may affect scoring this frame."""

    allow_scoring: bool
    require_neutral_reset: bool
    ignore_reason: str | None = None


@dataclass(frozen=True)
class NeutralResetFlags:
    """Derived neutral-reset helper flags for UI layers."""

    waiting_for_neutral: bool
    hold_progress_ms: float
    armed: bool


def evaluate_scoring_gate(
    *,
    game_state: MultiplayerGameState,
    validation_armed: bool,
    round_timed_out: bool,
    paused: bool,
    ambiguous: bool,
    validation_status: ValidationStatus,
) -> FairPlayDecision:
    """Block scoring before GO, after timeout, while paused, or during ambiguity."""
    if paused or game_state == MultiplayerGameState.PAUSED:
        return FairPlayDecision(False, validation_armed, "paused")
    if game_state != MultiplayerGameState.ROUND_ACTIVE:
        return FairPlayDecision(False, validation_armed, "not_round_active")
    if round_timed_out:
        return FairPlayDecision(False, validation_armed, "after_timeout")
    if ambiguous or validation_status == ValidationStatus.AMBIGUOUS:
        return FairPlayDecision(False, validation_armed, "ambiguous")
    if validation_status in {
        ValidationStatus.MULTIPLE_FACES,
        ValidationStatus.NO_FACE,
    }:
        return FairPlayDecision(False, validation_armed, "unstable_detection")
    if not validation_armed:
        return FairPlayDecision(False, False, "before_go")
    return FairPlayDecision(True, True, None)


def neutral_reset_flags(
    *,
    require_neutral_reset: bool,
    validation_armed: bool,
    neutral_hold_started: float | None,
    now: float,
    hold_ms: int,
) -> NeutralResetFlags:
    if not require_neutral_reset or validation_armed:
        return NeutralResetFlags(False, 0.0, validation_armed)
    if neutral_hold_started is None:
        return NeutralResetFlags(True, 0.0, False)
    progress = max(0.0, (now - neutral_hold_started) * 1000.0)
    return NeutralResetFlags(True, progress, progress >= hold_ms)
