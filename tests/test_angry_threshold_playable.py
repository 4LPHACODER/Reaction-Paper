"""Angry threshold should stay playable (≤ 0.40)."""

from __future__ import annotations

from pathlib import Path

from config.settings import Settings


def test_angry_threshold_defaults_playable() -> None:
    root = Path(__file__).resolve().parents[1]
    settings = Settings.load(
        project_root=root,
        environ={
            "ANGRY_THRESHOLD": "0.40",
            "HARD_MATCH_THRESHOLD": "0.55",
            "HARD_EXPRESSION_HOLD_MS": "100",
        },
    )
    assert settings.angry_threshold <= 0.40
    assert settings.hard_match_threshold <= 0.55


def test_env_angry_threshold_not_harder_than_playable_default() -> None:
    """Active project .env should not force angry above the playable ceiling."""
    root = Path(__file__).resolve().parents[1]
    settings = Settings.load(project_root=root)
    assert settings.angry_threshold <= 0.40


def test_empty_env_angry_and_scream_defaults() -> None:
    settings = Settings.load(project_root=Path(__file__).resolve().parents[1], environ={})
    assert settings.angry_threshold == 0.40
    assert settings.scream_threshold == 0.48
    assert settings.expression_smoothing_window == 3
