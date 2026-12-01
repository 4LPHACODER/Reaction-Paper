"""Production defaults and validation for Reaction Paper."""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.core.resource_manager import is_frozen

if TYPE_CHECKING:
    from config.settings import Settings

PRODUCTION_DEFAULTS: dict[str, str] = {
    "APP_ENV": "production",
    "DEBUG": "false",
    "LOG_LEVEL": "INFO",
    "STORAGE_MODE": "user_data",
    "SHOW_DEBUG_PANEL": "false",
    "SHOW_MULTIPLAYER_DEBUG_PANEL": "false",
    "ENABLE_TELEMETRY": "false",
    "ENABLE_HEALTH_CHECK": "true",
    "ENABLE_PERFORMANCE_MONITOR": "true",
    "ENABLE_SESSION_RECOVERY": "true",
    "ENABLE_ATOMIC_SESSION_WRITES": "true",
    "ENABLE_DATABASE_INTEGRITY_CHECK": "true",
    "ENABLE_LOCAL_CRASH_REPORTS": "true",
    "ENABLE_ADAPTIVE_AI_FPS": "true",
    "AI_MIN_PROCESSING_FPS": "12",
    "AI_MAX_PROCESSING_FPS": "30",
    "AI_MAX_RESULT_AGE_MS": "120",
    "AI_DROP_STALE_FRAMES": "true",
    "ENABLE_EXPRESSION_CALIBRATION": "false",
    "ENABLE_EXPRESSION_HYSTERESIS": "true",
    "EXPRESSION_HYSTERESIS_EXIT_DELTA": "0.05",
}


def production_env_overrides() -> dict[str, str]:
    """Return a copy of production-oriented environment defaults."""
    return dict(PRODUCTION_DEFAULTS)


def apply_production_defaults(environ: dict[str, str]) -> dict[str, str]:
    """Fill missing keys in ``environ`` with production defaults (does not override)."""
    merged = dict(environ)
    for key, value in PRODUCTION_DEFAULTS.items():
        if key not in merged or merged[key].strip() == "":
            merged[key] = value
    return merged


def validate_production_settings(settings: Settings) -> list[str]:
    """Return human-readable configuration errors for production deployment."""
    errors: list[str] = []
    if settings.app_env != "production" and not is_frozen():
        errors.append("APP_ENV should be 'production' for production validation")
    if settings.debug:
        errors.append("DEBUG must be false in production")
    if settings.storage_mode != "user_data" and not is_frozen():
        errors.append("STORAGE_MODE should be 'user_data' in production")
    if settings.show_debug_panel:
        errors.append("SHOW_DEBUG_PANEL should be disabled in production")
    if settings.enable_telemetry:
        errors.append("ENABLE_TELEMETRY should remain disabled for offline privacy defaults")
    if not settings.face_model_path.is_file() and not is_frozen():
        errors.append(f"Face model missing at {settings.face_model_path}")
    if settings.ai_min_processing_fps > settings.ai_max_processing_fps:
        errors.append("AI_MIN_PROCESSING_FPS must not exceed AI_MAX_PROCESSING_FPS")
    if settings.ai_max_result_age_ms < 0:
        errors.append("AI_MAX_RESULT_AGE_MS must be non-negative")
    return errors