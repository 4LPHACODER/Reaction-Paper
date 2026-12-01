"""Hard-mode scream threshold should stay playable (≤ 0.55)."""

from __future__ import annotations

from pathlib import Path

from config.settings import Settings


def test_scream_threshold_defaults_playable() -> None:
    root = Path(__file__).resolve().parents[1]
    settings = Settings.load(
        project_root=root,
        environ={
            "SCREAM_THRESHOLD": "0.48",
            "HARD_MATCH_THRESHOLD": "0.55",
            "HARD_EXPRESSION_HOLD_MS": "100",
        },
    )
    assert settings.scream_threshold <= 0.55
    assert settings.scream_threshold <= 0.48
    assert settings.hard_match_threshold <= 0.55
    assert settings.hard_expression_hold_ms <= 150


def test_env_scream_threshold_not_harder_than_playable_default() -> None:
    """Active project .env should not force scream above the playable ceiling."""
    root = Path(__file__).resolve().parents[1]
    settings = Settings.load(project_root=root)
    assert settings.scream_threshold <= 0.55
    assert settings.scream_threshold <= 0.48
