"""Tests for path resolution and storage layout helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

from config.production import apply_production_defaults, validate_production_settings
from config.settings import Settings
from src.core import resource_manager as rm


def test_project_root_points_at_repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delattr(rm.sys, "frozen", raising=False)
    monkeypatch.delattr(rm.sys, "_MEIPASS", raising=False)
    root = rm.project_root()
    assert (root / "config" / "settings.py").is_file()


def test_resolve_storage_roots_uses_project_storage_in_development(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delattr(rm.sys, "frozen", raising=False)
    roots = rm.resolve_storage_roots(
        {"APP_ENV": "development", "STORAGE_MODE": "project"},
    )
    assert roots.data_root.name == "storage"
    assert roots.captures == roots.data_root / "captures"


def test_resolve_storage_roots_uses_xdg_in_production_user_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delattr(rm.sys, "frozen", raising=False)
    xdg_data = Path("/tmp/rp-test-data")
    monkeypatch.setenv("XDG_DATA_HOME", str(xdg_data))
    roots = rm.resolve_storage_roots(
        {"APP_ENV": "production", "STORAGE_MODE": "user_data"},
    )
    assert roots.data_root == (xdg_data / "reaction-paper").resolve()
    assert roots.logs == roots.data_root / "logs"


def test_settings_load_remaps_paths_for_production_user_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delattr(rm.sys, "frozen", raising=False)
    xdg_data = tmp_path / "xdg-data"
    monkeypatch.setenv("XDG_DATA_HOME", str(xdg_data))
    xdg_config = tmp_path / "xdg-config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg_config))
    xdg_cache = tmp_path / "xdg-cache"
    monkeypatch.setenv("XDG_CACHE_HOME", str(xdg_cache))

    settings = Settings.load(
        project_root=tmp_path,
        environ={
            "APP_ENV": "production",
            "STORAGE_MODE": "user_data",
        },
    )
    assert settings.capture_dir == (xdg_data / "reaction-paper" / "captures").resolve()
    assert settings.log_file == (
        xdg_data / "reaction-paper" / "logs" / "reaction_paper.log"
    ).resolve()
    assert settings.preferences_path == (
        xdg_config / "reaction-paper" / "preferences" / "ui_settings.json"
    ).resolve()


def test_apply_production_defaults_fills_missing_keys() -> None:
    merged = apply_production_defaults({"APP_NAME": "Reaction Paper"})
    assert merged["APP_ENV"] == "production"
    assert merged["STORAGE_MODE"] == "user_data"
    assert merged["ENABLE_ADAPTIVE_AI_FPS"] == "true"


def test_validate_production_settings_flags_debug(tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={
            "APP_ENV": "production",
            "DEBUG": "true",
            "STORAGE_MODE": "user_data",
            "SHOW_DEBUG_PANEL": "true",
        },
    )
    errors = validate_production_settings(settings)
    assert any("DEBUG" in err for err in errors)
    assert any("SHOW_DEBUG_PANEL" in err for err in errors)