"""Runtime paths for development, frozen bundles, and platform user-data layouts."""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from config.settings import Settings

APP_SLUG = "reaction-paper"
WINDOWS_APP_DIR = "ReactionPaper"


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller (or similar) bundle."""
    if getattr(sys, "frozen", False):
        return True
    return hasattr(sys, "_MEIPASS")


def project_root() -> Path:
    """Repository root when unfrozen; bundle extraction root when frozen."""
    if is_frozen():
        return bundle_root()
    return Path(__file__).resolve().parent.parent.parent


def bundle_root() -> Path:
    """Root directory for read-only bundled assets (MEIPASS when frozen)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass).resolve()
    return Path(__file__).resolve().parent.parent.parent


def resource_path(*parts: str) -> Path:
    """Resolve a path relative to the bundle root (assets, models, etc.)."""
    return bundle_root().joinpath(*parts).resolve()


def _xdg_base(env_var: str, default: Path) -> Path:
    raw = os.environ.get(env_var)
    if raw and raw.strip():
        return Path(raw).expanduser().resolve()
    return default.expanduser().resolve()


def xdg_data_home() -> Path:
    return _xdg_base("XDG_DATA_HOME", Path.home() / ".local" / "share")


def xdg_config_home() -> Path:
    return _xdg_base("XDG_CONFIG_HOME", Path.home() / ".config")


def xdg_cache_home() -> Path:
    return _xdg_base("XDG_CACHE_HOME", Path.home() / ".cache")


def windows_local_app_data() -> Path:
    """Per-user Windows application data root (%LOCALAPPDATA%)."""
    raw = os.environ.get("LOCALAPPDATA")
    if raw and raw.strip():
        return Path(raw).expanduser().resolve()
    return (Path.home() / "AppData" / "Local").resolve()


def platform_user_data_root() -> Path:
    """Writable user-data root for frozen / production user_data mode."""
    if sys.platform == "win32":
        return windows_local_app_data() / WINDOWS_APP_DIR
    return xdg_data_home() / APP_SLUG


def platform_user_config_root() -> Path:
    if sys.platform == "win32":
        return windows_local_app_data() / WINDOWS_APP_DIR
    return xdg_config_home() / APP_SLUG


def platform_user_cache_root() -> Path:
    if sys.platform == "win32":
        return windows_local_app_data() / WINDOWS_APP_DIR
    return xdg_cache_home() / APP_SLUG


class StorageRoots:
    """Resolved writable storage locations."""

    __slots__ = (
        "data_root",
        "config_root",
        "cache_root",
        "captures",
        "sessions",
        "reports",
        "database",
        "logs",
        "preferences",
        "temp",
        "music",
    )

    def __init__(
        self,
        *,
        data_root: Path,
        config_root: Path,
        cache_root: Path,
    ) -> None:
        self.data_root = data_root
        self.config_root = config_root
        self.cache_root = cache_root
        self.captures = data_root / "captures"
        self.sessions = data_root / "sessions"
        self.reports = data_root / "reports"
        self.database = data_root / "database"
        self.logs = data_root / "logs"
        self.preferences = config_root / "preferences"
        self.temp = cache_root / "temp"
        self.music = data_root / "music"


def _env_value(source: Mapping[str, str] | None, key: str, default: str = "") -> str:
    if source is None:
        return os.environ.get(key, default)
    return source.get(key, default)


def uses_user_storage_layout(
    settings_or_env: Settings | Mapping[str, str] | None = None,
) -> bool:
    """True when app should use platform user dirs instead of project-local storage."""
    if is_frozen():
        return True
    if settings_or_env is None:
        app_env = os.environ.get("APP_ENV", "development").strip().lower()
        storage_mode = os.environ.get("STORAGE_MODE", "project").strip().lower()
    elif isinstance(settings_or_env, Mapping):
        app_env = _env_value(settings_or_env, "APP_ENV", "development").strip().lower()
        storage_mode = _env_value(settings_or_env, "STORAGE_MODE", "project").strip().lower()
    else:
        app_env = settings_or_env.app_env.strip().lower()
        storage_mode = settings_or_env.storage_mode.strip().lower()
    return app_env == "production" and storage_mode == "user_data"


def resolve_storage_roots(
    settings_or_env: Settings | Mapping[str, str] | None = None,
) -> StorageRoots:
    """Resolve data/config/cache roots for the current runtime."""
    if uses_user_storage_layout(settings_or_env):
        data_root = platform_user_data_root()
        config_root = platform_user_config_root()
        cache_root = platform_user_cache_root()
    else:
        root = project_root()
        data_root = root / "storage"
        config_root = root / "storage"
        cache_root = root / "storage"
    return StorageRoots(
        data_root=data_root,
        config_root=config_root,
        cache_root=cache_root,
    )


def capture_dir(roots: StorageRoots | None = None) -> Path:
    roots = roots or resolve_storage_roots()
    return roots.captures


def sessions_dir(roots: StorageRoots | None = None) -> Path:
    roots = roots or resolve_storage_roots()
    return roots.sessions


def reports_dir(roots: StorageRoots | None = None) -> Path:
    roots = roots or resolve_storage_roots()
    return roots.reports


def database_dir(roots: StorageRoots | None = None) -> Path:
    roots = roots or resolve_storage_roots()
    return roots.database


def logs_dir(roots: StorageRoots | None = None) -> Path:
    roots = roots or resolve_storage_roots()
    return roots.logs


def preferences_dir(roots: StorageRoots | None = None) -> Path:
    roots = roots or resolve_storage_roots()
    return roots.preferences


def temp_dir(roots: StorageRoots | None = None) -> Path:
    roots = roots or resolve_storage_roots()
    return roots.temp


def apply_user_storage_to_settings(settings: Settings) -> Settings:
    """Remap project-local storage paths to XDG/user_data layout."""
    if is_frozen() or (
        settings.app_env == "production" and settings.storage_mode == "user_data"
    ):
        pass
    else:
        return settings
    roots = resolve_storage_roots(settings)
    return replace(
        settings,
        log_dir=logs_dir(roots),
        log_file=logs_dir(roots) / "reaction_paper.log",
        capture_dir=capture_dir(roots),
        session_dir=sessions_dir(roots),
        pdf_output_dir=reports_dir(roots),
        pdf_round_output_dir=reports_dir(roots) / "rounds",
        pdf_game_output_dir=reports_dir(roots) / "games",
        pdf_temp_dir=temp_dir(roots),
        pdf_metadata_dir=reports_dir(roots) / "metadata",
        multiplayer_capture_dir=capture_dir(roots) / "multiplayer",
        multiplayer_pdf_output_dir=reports_dir(roots) / "multiplayer",
        multiplayer_database_path=database_dir(roots) / "reaction_paper.db",
        multiplayer_session_dir=sessions_dir(roots) / "multiplayer",
        preferences_path=preferences_dir(roots) / "ui_settings.json",
    )