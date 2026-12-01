"""Tests for persisted UI preferences."""

from __future__ import annotations

from pathlib import Path

from config.settings import Settings
from src.ui.preferences import UIPreferences, apply_preferences, merge_preferences_into_settings


def test_ui_preferences_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "prefs.json"
    prefs = UIPreferences(
        ui_theme="light",
        ui_accent_color="#FF00AA",
        master_volume=0.5,
        enable_animations=False,
    )
    prefs.save(path)
    loaded = UIPreferences.load(path)
    assert loaded.ui_theme == "light"
    assert loaded.ui_accent_color == "#FF00AA"
    assert loaded.master_volume == 0.5
    assert loaded.enable_animations is False


def test_apply_preferences_overrides_known_keys() -> None:
    base = {"ui_theme": "dark", "master_volume": 0.7, "app_name": "Reaction Paper"}
    prefs = UIPreferences(ui_theme="light", master_volume=0.4)
    merged = apply_preferences(base, prefs)
    assert merged["ui_theme"] == "light"
    assert merged["master_volume"] == 0.4
    assert merged["app_name"] == "Reaction Paper"


def test_apply_preferences_respects_save_flag() -> None:
    base = {"ui_theme": "dark"}
    prefs = UIPreferences(ui_theme="light")
    merged = apply_preferences(base, prefs, save_user_preferences=False)
    assert merged["ui_theme"] == "dark"


def test_merge_preferences_replaces_frozen_settings(tmp_path: Path) -> None:
    settings = Settings.load(project_root=tmp_path, environ={})
    prefs = UIPreferences(enable_reduced_motion=True)
    updated = merge_preferences_into_settings(settings, prefs)
    assert updated is not settings
    assert updated.enable_reduced_motion is True