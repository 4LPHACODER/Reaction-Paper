"""Frozen competitive multiplayer match configuration."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from src.core.enums import DifficultyLevel, ExpressionLabel
from src.game.difficulty import DifficultyConfig
from src.game.rhythm_mode import apply_rhythm_to_difficulty, round_transition_ms_for_level

if TYPE_CHECKING:
    from config.settings import Settings


class MultiplayerCompetitionMode(str, Enum):
    """Head-to-head rule sets for Phase 5 gameplay."""

    RACE = "race"
    SURVIVAL = "survival"


@dataclass(frozen=True)
class MultiplayerGameConfig:
    """Resolved parameters for one competitive multiplayer match."""

    mode: MultiplayerCompetitionMode
    difficulty: DifficultyConfig
    enabled_expressions: tuple[ExpressionLabel, ...]
    countdown_seconds: float = 3.0
    round_transition_seconds: float = 1.0
    round_feedback_seconds: float = 0.5
    require_neutral_reset: bool = True
    neutral_reset_hold_ms: int = 500
    neutral_target_score_max: float = 0.25
    challenge_seed: int | None = None
    allow_consecutive_same_challenge: bool = False
    enable_first_reaction_bonus: bool = False
    first_reaction_bonus_points: int = 25
    starting_lives: int = 3
    progressive_round_interval: int = 3
    progressive_duration_delta: float = 0.5
    min_round_duration_seconds: float = 2.0
    wait_for_all_players: bool = True
    enable_countdown_every_round: bool = False
    enable_pre_round_countdown: bool = True

    @classmethod
    def from_settings(
        cls,
        settings: Settings | object | None = None,
        *,
        mode: MultiplayerCompetitionMode | str | None = None,
        difficulty: DifficultyConfig | None = None,
        difficulty_level: DifficultyLevel | None = None,
        **overrides: object,
    ) -> MultiplayerGameConfig:
        resolved_mode = _resolve_mode(settings, mode)
        resolved_difficulty = _resolve_difficulty(settings, difficulty, difficulty_level)
        if settings is not None:
            resolved_difficulty = apply_rhythm_to_difficulty(settings, resolved_difficulty)  # type: ignore[arg-type]
        expressions = _resolve_expressions(settings)

        defaults = cls(
            mode=resolved_mode,
            difficulty=resolved_difficulty,
            enabled_expressions=expressions,
        )
        fields = {
            "countdown_seconds": float(
                getattr(settings, "multiplayer_countdown_seconds", defaults.countdown_seconds)
                if settings is not None
                else defaults.countdown_seconds
            ),
            "round_transition_seconds": _ms_to_seconds(
                round_transition_ms_for_level(settings, resolved_difficulty.level)  # type: ignore[arg-type]
                if settings is not None
                else None,
                defaults.round_transition_seconds,
            ),
            "require_neutral_reset": bool(
                getattr(settings, "require_neutral_reset", defaults.require_neutral_reset)
                and getattr(
                    settings,
                    "enable_neutral_reset_between_rounds",
                    defaults.require_neutral_reset,
                )
                if settings is not None
                else defaults.require_neutral_reset
            ),
            "neutral_reset_hold_ms": int(
                getattr(settings, "neutral_reset_hold_ms", defaults.neutral_reset_hold_ms)
                if settings is not None
                else defaults.neutral_reset_hold_ms
            ),
            "neutral_target_score_max": float(
                getattr(settings, "neutral_target_score_max", defaults.neutral_target_score_max)
                if settings is not None
                else defaults.neutral_target_score_max
            ),
            "challenge_seed": getattr(settings, "challenge_seed", None) if settings else None,
            "allow_consecutive_same_challenge": bool(
                getattr(
                    settings,
                    "allow_consecutive_same_challenge",
                    defaults.allow_consecutive_same_challenge,
                )
                if settings is not None
                else defaults.allow_consecutive_same_challenge
            ),
            "enable_first_reaction_bonus": bool(
                getattr(
                    settings, "enable_first_reaction_bonus", defaults.enable_first_reaction_bonus
                )
                if settings is not None
                else defaults.enable_first_reaction_bonus
            ),
            "first_reaction_bonus_points": int(
                getattr(
                    settings,
                    "first_reaction_bonus_points",
                    defaults.first_reaction_bonus_points,
                )
                if settings is not None
                else defaults.first_reaction_bonus_points
            ),
            "starting_lives": int(
                getattr(settings, "multiplayer_starting_lives", defaults.starting_lives)
                if settings is not None
                else defaults.starting_lives
            ),
            "progressive_round_interval": int(
                getattr(
                    settings,
                    "multiplayer_progressive_round_interval",
                    defaults.progressive_round_interval,
                )
                if settings is not None
                else defaults.progressive_round_interval
            ),
            "progressive_duration_delta": float(
                getattr(
                    settings,
                    "multiplayer_progressive_duration_delta",
                    defaults.progressive_duration_delta,
                )
                if settings is not None
                else defaults.progressive_duration_delta
            ),
            "min_round_duration_seconds": float(
                getattr(
                    settings,
                    "multiplayer_min_round_duration_seconds",
                    defaults.min_round_duration_seconds,
                )
                if settings is not None
                else defaults.min_round_duration_seconds
            ),
            "wait_for_all_players": bool(
                getattr(settings, "multiplayer_wait_for_all_players", defaults.wait_for_all_players)
                if settings is not None
                else defaults.wait_for_all_players
            ),
            "enable_countdown_every_round": bool(
                getattr(
                    settings,
                    "enable_countdown_every_round",
                    defaults.enable_countdown_every_round,
                )
                if settings is not None
                else defaults.enable_countdown_every_round
            ),
            "enable_pre_round_countdown": bool(
                getattr(
                    settings,
                    "enable_pre_round_countdown",
                    defaults.enable_pre_round_countdown,
                )
                if settings is not None
                else defaults.enable_pre_round_countdown
            ),
        }
        for key, value in overrides.items():
            if hasattr(defaults, key):
                fields[key] = value
        return MultiplayerGameConfig(
            mode=resolved_mode,
            difficulty=resolved_difficulty,
            enabled_expressions=expressions,
            **fields,
        )


def round_duration_for_number(config: MultiplayerGameConfig, round_number: int) -> float:
    """Progressive difficulty: shorten duration every N completed rounds."""
    if round_number <= 0:
        raise ValueError("round_number must be positive")
    base = float(config.difficulty.round_duration_seconds)
    interval = max(1, config.progressive_round_interval)
    steps = (round_number - 1) // interval
    reduced = base - steps * config.progressive_duration_delta
    return max(config.min_round_duration_seconds, reduced)


def _resolve_mode(
    settings: object | None,
    mode: MultiplayerCompetitionMode | str | None,
) -> MultiplayerCompetitionMode:
    if mode is not None:
        if isinstance(mode, MultiplayerCompetitionMode):
            return mode
        return MultiplayerCompetitionMode(str(mode).lower())
    if settings is not None:
        raw = getattr(settings, "multiplayer_competition_mode", None) or getattr(
            settings, "multiplayer_game_mode", None
        )
        if raw:
            return MultiplayerCompetitionMode(str(raw).lower())
    return MultiplayerCompetitionMode.RACE


def _resolve_difficulty(
    settings: object | None,
    difficulty: DifficultyConfig | None,
    level: DifficultyLevel | None,
) -> DifficultyConfig:
    if difficulty is not None:
        return difficulty
    resolved_level = level or DifficultyLevel.NORMAL
    if settings is not None:
        return DifficultyConfig.from_level(resolved_level, settings)  # type: ignore[arg-type]
    defaults = {
        DifficultyLevel.EASY: (4, 5.0, 0.65, 250),
        DifficultyLevel.NORMAL: (8, 3.0, 0.80, 180),
        DifficultyLevel.HARD: (12, 1.5, 0.90, 100),
    }
    rounds, duration, threshold, hold = defaults[resolved_level]
    return DifficultyConfig(
        level=resolved_level,
        total_rounds=rounds,
        round_duration_seconds=duration,
        match_threshold=threshold,
        expression_hold_ms=hold,
    )


def _resolve_expressions(settings: object | None) -> tuple[ExpressionLabel, ...]:
    if settings is not None:
        raw = getattr(settings, "enabled_expressions", None)
        if raw:
            return tuple(raw)
    return (
        ExpressionLabel.SMILE,
        ExpressionLabel.SAD,
        ExpressionLabel.SCREAM,
        ExpressionLabel.ANGRY,
    )


def _ms_to_seconds(value: object | None, default_seconds: float) -> float:
    if value is None:
        return default_seconds
    try:
        return float(value) / 1000.0
    except (TypeError, ValueError):
        return default_seconds
