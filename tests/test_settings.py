"""Tests for environment configuration loading."""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import Settings
from src.core.enums import DifficultyLevel, ExpressionLabel
from src.core.exceptions import ConfigurationError
from src.game.difficulty import DifficultyConfig


def test_load_defaults_when_env_empty(tmp_path: Path) -> None:
    settings = Settings.load(project_root=tmp_path, environ={})
    assert settings.app_name == "Reaction Paper"
    assert settings.app_version == "1.2.0"
    assert settings.camera_index == 0
    assert settings.smile_threshold == 0.45
    assert settings.face_model_path == (tmp_path / "models" / "face_landmarker.task").resolve()
    assert settings.log_file == (tmp_path / "storage" / "logs" / "reaction_paper.log").resolve()
    assert ExpressionLabel.SMILE in settings.enabled_expressions


def test_load_valid_environment_overrides(tmp_path: Path) -> None:
    environ = {
        "APP_NAME": "Test Paper",
        "CAMERA_WIDTH": "640",
        "SMILE_THRESHOLD": "0.75",
        "DEBUG": "false",
        "ENABLED_EXPRESSIONS": "smile,angry",
        "FACE_MODEL_PATH": "custom/model.task",
    }
    settings = Settings.load(project_root=tmp_path, environ=environ)
    assert settings.app_name == "Test Paper"
    assert settings.camera_width == 640
    assert settings.smile_threshold == 0.75
    assert settings.debug is False
    assert settings.enabled_expressions == (ExpressionLabel.SMILE, ExpressionLabel.ANGRY)
    assert settings.face_model_path == (tmp_path / "custom" / "model.task").resolve()


def test_invalid_numerical_value_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="SMILE_THRESHOLD"):
        Settings.load(project_root=tmp_path, environ={"SMILE_THRESHOLD": "not-a-number"})


def test_out_of_range_value_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="FACE_DETECTION_CONFIDENCE"):
        Settings.load(project_root=tmp_path, environ={"FACE_DETECTION_CONFIDENCE": "1.5"})


def test_missing_env_uses_defaults(tmp_path: Path) -> None:
    settings = Settings.load(project_root=tmp_path, environ={"APP_ENV": "production"})
    assert settings.app_env == "production"
    assert settings.expression_hold_ms == 180
    assert settings.max_faces == 1


def test_expression_threshold_lookup(tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={"ANGRY_THRESHOLD": "0.42"},
    )
    assert settings.expression_threshold(ExpressionLabel.ANGRY) == 0.42


def test_phase2_defaults_when_env_empty(tmp_path: Path) -> None:
    settings = Settings.load(project_root=tmp_path, environ={})
    assert settings.difficulty == "normal"
    assert settings.game_mode == "single_player"
    assert settings.easy_total_rounds == 4
    assert settings.normal_match_threshold == 0.80
    assert settings.hard_expression_hold_ms == 100
    assert settings.correct_score == 100
    assert settings.enable_streak_bonus is True
    assert settings.capture_dir == (tmp_path / "storage" / "captures").resolve()
    assert settings.session_dir == (tmp_path / "storage" / "sessions").resolve()
    assert settings.show_countdown is True
    assert settings.enable_pdf_export is True


def test_phase3_defaults_when_env_empty(tmp_path: Path) -> None:
    settings = Settings.load(project_root=tmp_path, environ={})
    assert settings.enable_pdf_generation is True
    assert settings.pdf_template == "photobooth"
    assert settings.pdf_theme == "light"
    assert settings.pdf_primary_color == "#111827"
    assert settings.pdf_accent_color == "#6366F1"
    assert settings.pdf_background_color == "#FFFFFF"
    assert settings.pdf_image_fit == "contain"
    assert settings.pdf_output_dir == (tmp_path / "storage" / "reports").resolve()
    assert settings.report_retention_days == 7


def test_invalid_color_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="Invalid color"):
        Settings.load(project_root=tmp_path, environ={"PDF_PRIMARY_COLOR": "red"})


def test_color_parsed_as_uppercase_hex(tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={"PDF_ACCENT_COLOR": "#6366f1"},
    )
    assert settings.pdf_accent_color == "#6366F1"


def test_report_config_from_settings_uses_pdf_fields(tmp_path: Path) -> None:
    from src.reports.report_config import ReportConfig

    settings = Settings.load(
        project_root=tmp_path,
        environ={
            "PDF_THEME": "light",
            "PDF_IMAGE_FIT": "contain",
            "PDF_PRIMARY_COLOR": "#111827",
            "PDF_PHOTOS_PER_PAGE": "6",
        },
    )
    cfg = ReportConfig.from_settings(settings)
    assert cfg.theme == "light"
    assert cfg.image_fit == "contain"
    assert cfg.primary_color == "#111827"
    assert cfg.photos_per_page == 6


def test_easy_difficulty_env_overrides_and_difficulty_config(tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={
            "EASY_TOTAL_ROUNDS": "6",
            "EASY_ROUND_DURATION_SECONDS": "10",
            "EASY_MATCH_THRESHOLD": "0.55",
            "EASY_EXPRESSION_HOLD_MS": "250",
        },
    )
    assert settings.easy_total_rounds == 6
    assert settings.easy_round_duration_seconds == 10.0
    config = settings.difficulty_config(DifficultyLevel.EASY)
    assert isinstance(config, DifficultyConfig)
    assert config.total_rounds == 6
    assert config.round_duration_seconds == 10.0
    assert config.match_threshold == 0.55
    assert config.expression_hold_ms == 250


def test_invalid_difficulty_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="DIFFICULTY"):
        Settings.load(project_root=tmp_path, environ={"DIFFICULTY": "insane"})


def test_phase6_defaults_when_env_empty(tmp_path: Path) -> None:
    settings = Settings.load(project_root=tmp_path, environ={})
    assert settings.app_tagline == "Make a face. Make it count."
    assert settings.ui_theme == "dark"
    assert settings.ui_accent_color == "#7C5CFC"
    assert settings.enable_animations is True
    assert settings.enable_audio is False
    assert settings.enable_sound is False
    assert settings.save_user_preferences is True
    assert settings.preferences_path == (
        tmp_path / "storage" / "preferences" / "ui_settings.json"
    ).resolve()


def test_enable_audio_syncs_with_enable_sound(tmp_path: Path) -> None:
    settings = Settings.load(project_root=tmp_path, environ={"ENABLE_AUDIO": "true"})
    assert settings.enable_audio is True
    assert settings.enable_sound is True


def test_enable_advanced_animations_follows_enable_animations(tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={"ENABLE_ANIMATIONS": "false"},
    )
    assert settings.enable_animations is False
    assert settings.enable_advanced_animations is False


def test_phase7_defaults_when_env_empty(tmp_path: Path) -> None:
    settings = Settings.load(project_root=tmp_path, environ={})
    assert settings.storage_mode == "project"
    assert settings.enable_adaptive_ai_fps is False
    assert settings.ai_min_processing_fps == 12
    assert settings.ai_max_processing_fps == 30
    assert settings.enable_expression_hysteresis is False
    assert settings.enable_session_recovery is False
    assert settings.enable_atomic_session_writes is True
    assert settings.enable_health_check is False


def test_phase7_env_round_trip(tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={
            "STORAGE_MODE": "user_data",
            "ENABLE_ADAPTIVE_AI_FPS": "true",
            "AI_MAX_RESULT_AGE_MS": "200",
            "ENABLE_EXPRESSION_HYSTERESIS": "true",
            "EXPRESSION_HYSTERESIS_EXIT_DELTA": "0.08",
            "ENABLE_SESSION_RECOVERY": "true",
            "ENABLE_PERFORMANCE_MONITOR": "true",
        },
    )
    assert settings.storage_mode == "user_data"
    assert settings.enable_adaptive_ai_fps is True
    assert settings.ai_max_result_age_ms == 200
    assert settings.enable_expression_hysteresis is True
    assert settings.expression_hysteresis_exit_delta == 0.08
    assert settings.enable_session_recovery is True
    assert settings.enable_performance_monitor is True
