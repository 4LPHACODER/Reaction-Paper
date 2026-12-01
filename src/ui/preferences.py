"""Persistent UI preference storage for Phase 6 settings overlays."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

_PREFERENCES_VERSION = 1


@dataclass
class UIPreferences:
    """User-editable UI settings saved beside environment defaults."""

    version: int = _PREFERENCES_VERSION
    ui_theme: str | None = None
    enable_reduced_motion: bool | None = None
    enable_high_contrast_mode: bool | None = None
    enable_colorblind_friendly_mode: bool | None = None
    ui_accent_color: str | None = None
    ui_background_color: str | None = None
    ui_surface_color: str | None = None
    ui_primary_text_color: str | None = None
    ui_display_font: str | None = None
    ui_body_font: str | None = None
    ui_monospace_font: str | None = None
    ui_font_scale: float | None = None
    enable_animations: bool | None = None
    enable_sound_effects: bool | None = None
    enable_background_music: bool | None = None
    background_music_path: str | None = None
    master_volume: float | None = None
    music_volume: float | None = None
    sfx_volume: float | None = None
    window_width: int | None = None
    window_height: int | None = None
    remember_window_geometry: bool | None = None
    onboarding_complete: bool | None = None
    show_countdown: bool | None = None
    show_score: bool | None = None
    show_streak: bool | None = None
    enable_keyboard_navigation: bool | None = None
    enable_flash_effects: bool | None = None
    pdf_template: str | None = None
    enable_report_template_selector: bool | None = None
    enable_quick_pdf_export: bool | None = None

    @classmethod
    def load(cls, path: Path) -> UIPreferences:
        """Load preferences from ``path``; missing file returns empty overrides."""
        if not path.is_file():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()
        if not isinstance(raw, dict):
            return cls()
        kwargs: dict[str, Any] = {}
        allowed = {f.name for f in fields(cls)}
        for key, value in raw.items():
            if key in allowed and value is not None:
                kwargs[key] = value
        return cls(**kwargs)

    def save(self, path: Path) -> None:
        """Write non-default overrides to JSON."""
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {k: v for k, v in asdict(self).items() if v is not None}
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def to_overrides(self) -> dict[str, Any]:
        """Return only keys with explicit user values."""
        return {k: v for k, v in asdict(self).items() if v is not None and k != "version"}


def apply_preferences(
    settings_dict: dict[str, Any],
    preferences: UIPreferences | dict[str, Any] | None,
    *,
    save_user_preferences: bool = True,
) -> dict[str, Any]:
    """Merge ``preferences`` onto ``settings_dict`` (preferences win when set)."""
    merged = dict(settings_dict)
    if not save_user_preferences or preferences is None:
        return merged
    if isinstance(preferences, UIPreferences):
        overrides = preferences.to_overrides()
    else:
        overrides = {k: v for k, v in preferences.items() if v is not None}
    for key, value in overrides.items():
        if key in merged:
            merged[key] = value
    return merged


_PREFERENCE_FIELDS = frozenset(f.name for f in fields(UIPreferences)) - {"version"}


def preferences_from_settings(settings: object) -> UIPreferences:
    """Build a full prefs snapshot from a Settings instance."""
    kwargs: dict[str, Any] = {}
    for name in _PREFERENCE_FIELDS:
        if hasattr(settings, name):
            kwargs[name] = getattr(settings, name)
    return UIPreferences(**{k: v for k, v in kwargs.items() if v is not None})


def merge_preferences_into_settings(settings: object, preferences: UIPreferences) -> object:
    """Apply user overrides onto Settings; frozen dataclasses use ``dataclasses.replace``."""
    from dataclasses import fields, is_dataclass, replace

    overrides = preferences.to_overrides()
    if not overrides:
        return settings
    if is_dataclass(settings):
        allowed = {f.name for f in fields(settings)}
        updates = {key: value for key, value in overrides.items() if key in allowed}
        if not updates:
            return settings
        return replace(settings, **updates)
    for key, value in overrides.items():
        if hasattr(settings, key):
            setattr(settings, key, value)
    return settings