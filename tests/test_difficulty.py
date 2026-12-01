"""Unit tests for difficulty profiles."""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import Settings
from src.core.enums import DifficultyLevel
from src.game.difficulty import DifficultyConfig


@pytest.mark.parametrize(
    ("level", "rounds", "duration", "threshold", "hold"),
    [
        (DifficultyLevel.EASY, 4, 5.0, 0.65, 250),
        (DifficultyLevel.NORMAL, 8, 3.0, 0.80, 180),
        (DifficultyLevel.HARD, 12, 1.5, 0.55, 100),
    ],
)
def test_builtin_defaults(
    level: DifficultyLevel,
    rounds: int,
    duration: float,
    threshold: float,
    hold: int,
    tmp_path: Path,
) -> None:
    settings = Settings.load(project_root=tmp_path, environ={})
    config = DifficultyConfig.from_level(level, settings)
    assert config.level == level
    assert config.total_rounds == rounds
    assert config.round_duration_seconds == duration
    assert config.match_threshold == threshold
    assert config.expression_hold_ms == hold


def test_settings_override_easy_fields(tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={
            "EASY_TOTAL_ROUNDS": "6",
            "EASY_ROUND_DURATION_SECONDS": "10",
            "EASY_MATCH_THRESHOLD": "0.55",
            "EASY_EXPRESSION_HOLD_MS": "250",
        },
    )
    config = DifficultyConfig.from_level(DifficultyLevel.EASY, settings)
    assert config.total_rounds == 6
    assert config.round_duration_seconds == 10.0
    assert config.match_threshold == 0.55
    assert config.expression_hold_ms == 250
