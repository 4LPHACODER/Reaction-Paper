"""Difficulty profiles for single-player gameplay."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.core.enums import DifficultyLevel

if TYPE_CHECKING:
    from config.settings import Settings

_BUILTIN_DEFAULTS: dict[DifficultyLevel, dict[str, float | int]] = {
    DifficultyLevel.EASY: {
        "total_rounds": 4,
        "round_duration_seconds": 5.0,
        "match_threshold": 0.65,
        "expression_hold_ms": 250,
    },
    DifficultyLevel.NORMAL: {
        "total_rounds": 8,
        "round_duration_seconds": 3.0,
        "match_threshold": 0.80,
        "expression_hold_ms": 180,
    },
    DifficultyLevel.HARD: {
        "total_rounds": 12,
        "round_duration_seconds": 1.5,
        "match_threshold": 0.55,
        "expression_hold_ms": 100,
    },
}


@dataclass(frozen=True)
class DifficultyConfig:
    """Resolved difficulty parameters for one gameplay session."""

    level: DifficultyLevel
    total_rounds: int
    round_duration_seconds: float
    match_threshold: float
    expression_hold_ms: int

    @classmethod
    def from_level(cls, level: DifficultyLevel, settings: Settings) -> DifficultyConfig:
        """Build a profile from ``settings``, using per-level env fields when present."""
        defaults = _BUILTIN_DEFAULTS[level]
        prefix = level.value

        total_rounds = _read_int(
            settings,
            f"{prefix}_total_rounds",
            int(defaults["total_rounds"]),
        )
        round_duration_seconds = _read_float(
            settings,
            f"{prefix}_round_duration_seconds",
            float(defaults["round_duration_seconds"]),
        )
        match_threshold = _read_float(
            settings,
            f"{prefix}_match_threshold",
            float(defaults["match_threshold"]),
        )
        expression_hold_ms = _read_int(
            settings,
            f"{prefix}_expression_hold_ms",
            int(defaults["expression_hold_ms"]),
        )

        return cls(
            level=level,
            total_rounds=total_rounds,
            round_duration_seconds=round_duration_seconds,
            match_threshold=match_threshold,
            expression_hold_ms=expression_hold_ms,
        )


def _read_int(settings: object, attribute: str, default: int) -> int:
    value = getattr(settings, attribute, None)
    return default if value is None else int(value)


def _read_float(settings: object, attribute: str, default: float) -> float:
    value = getattr(settings, attribute, None)
    return default if value is None else float(value)
