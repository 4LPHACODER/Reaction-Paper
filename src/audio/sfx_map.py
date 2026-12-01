"""SFX name → relative filename under assets/sounds/."""

from __future__ import annotations

from typing import Final

COUNTDOWN_TICK: Final[str] = "tick.wav"
GO: Final[str] = "go.wav"
CORRECT: Final[str] = "correct.wav"
INCORRECT: Final[str] = "incorrect.wav"
COMBO: Final[str] = "combo.wav"
ROUND_COMPLETE: Final[str] = "round_complete.wav"
VICTORY: Final[str] = "victory.wav"
CLICK: Final[str] = "click.wav"
CAPTURE: Final[str] = "capture.wav"

SFX_FILES: Final[dict[str, str]] = {
    "countdown_tick": COUNTDOWN_TICK,
    "go": GO,
    "correct": CORRECT,
    "incorrect": INCORRECT,
    "combo": COMBO,
    "round_complete": ROUND_COMPLETE,
    "victory": VICTORY,
    "click": CLICK,
    "capture": CAPTURE,
}