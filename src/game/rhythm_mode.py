"""Rhythm-mode round duration helpers."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from src.audio.beat_detector import manual_bpm_timeline, timeline_from_audio_file
from src.audio.beat_timeline import BeatTimeline
from src.core.enums import DifficultyLevel
from src.game.difficulty import DifficultyConfig

if TYPE_CHECKING:
    from config.settings import Settings

_DEFAULT_MANUAL_BPM = 120.0


def beats_per_challenge_for_level(settings: Settings, level: DifficultyLevel) -> int:
    attr = f"{level.value}_beats_per_challenge"
    default = {DifficultyLevel.EASY: 8, DifficultyLevel.NORMAL: 4, DifficultyLevel.HARD: 2}[level]
    value = int(getattr(settings, attr, default))
    return max(1, value)


def resolve_beat_timeline(settings: Settings) -> BeatTimeline | None:
    music_path = Path(getattr(settings, "background_music_path", ""))
    offset_ms = int(getattr(settings, "beat_offset_ms", 0))
    configured_bpm = float(getattr(settings, "music_bpm", 0))

    if configured_bpm > 0:
        return manual_bpm_timeline(configured_bpm, offset_ms=offset_ms)

    if music_path.is_file():
        from_music = timeline_from_audio_file(music_path, bpm=None, offset_ms=offset_ms)
        if from_music is not None:
            return from_music

    default_on = bool(getattr(settings, "rhythm_mode_default", False))
    if default_on:
        return manual_bpm_timeline(_DEFAULT_MANUAL_BPM, offset_ms=offset_ms)
    return None


def rhythm_round_duration_seconds(settings: Settings, level: DifficultyLevel) -> float | None:
    if not bool(getattr(settings, "enable_rhythm_mode", False)):
        return None
    timeline = resolve_beat_timeline(settings)
    if timeline is None:
        return None
    beats = beats_per_challenge_for_level(settings, level)
    duration = timeline.duration_for_beats(beats)
    return duration if duration > 0 else None


def apply_rhythm_to_difficulty(
    settings: Settings,
    difficulty: DifficultyConfig,
) -> DifficultyConfig:
    """Override ``round_duration_seconds`` when rhythm mode has a usable timeline."""
    duration = rhythm_round_duration_seconds(settings, difficulty.level)
    if duration is None:
        return difficulty
    return replace(difficulty, round_duration_seconds=duration)


def round_transition_ms_for_level(settings: Settings, level: DifficultyLevel) -> int:
    attr = f"{level.value}_round_transition_ms"
    fallback = int(getattr(settings, "round_transition_ms", 400))
    return int(getattr(settings, attr, fallback))