"""Beat timeline and rhythm-mode duration tests."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from config.settings import Settings
from src.audio.beat_detector import manual_bpm_timeline
from src.audio.beat_timeline import BeatTimeline
from src.core.enums import DifficultyLevel
from src.game.difficulty import DifficultyConfig
from src.game.rhythm_mode import apply_rhythm_to_difficulty, rhythm_round_duration_seconds


def test_manual_bpm_timeline_intervals() -> None:
    timeline = manual_bpm_timeline(120, offset_ms=0, duration_ms=2_000)
    assert timeline is not None
    assert timeline.beat_interval_ms == 500.0
    assert timeline.duration_for_beats(4) == 2.0


def test_beat_timeline_dataclass_duration() -> None:
    timeline = BeatTimeline(bpm=60, beat_times_ms=(0, 1000, 2000))
    assert timeline.duration_for_beats(2) == 2.0


def test_rhythm_mode_overrides_normal_duration(tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={
            "ENABLE_RHYTHM_MODE": "true",
            "MUSIC_BPM": "120",
        },
    )
    base = DifficultyConfig.from_level(DifficultyLevel.NORMAL, settings)
    merged = apply_rhythm_to_difficulty(settings, base)
    assert merged.round_duration_seconds == 2.0


def test_rhythm_mode_fallback_without_timeline(tmp_path: Path) -> None:
    settings = Settings.load(project_root=tmp_path, environ={"ENABLE_RHYTHM_MODE": "false"})
    base = DifficultyConfig.from_level(DifficultyLevel.HARD, settings)
    duration = rhythm_round_duration_seconds(settings, DifficultyLevel.HARD)
    assert duration is None
    assert apply_rhythm_to_difficulty(settings, base) == base


def test_rhythm_mode_beats_per_difficulty(tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={
            "ENABLE_RHYTHM_MODE": "true",
            "MUSIC_BPM": "60",
        },
    )
    easy = replace(DifficultyConfig.from_level(DifficultyLevel.EASY, settings))
    applied = apply_rhythm_to_difficulty(settings, easy)
    assert applied.round_duration_seconds == 8.0
    assert rhythm_round_duration_seconds(settings, DifficultyLevel.HARD) == 2.0