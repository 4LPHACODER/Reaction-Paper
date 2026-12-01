"""Typed environment configuration for Reaction Paper."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from dotenv import load_dotenv

from src.core.enums import DifficultyLevel, ExpressionLabel
from src.core.exceptions import ConfigurationError
from src.core.version import APP_NAME, __version__

if TYPE_CHECKING:
    from src.game.difficulty import DifficultyConfig

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None or value.strip() == "":
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ConfigurationError(f"Invalid boolean value: {value!r}")


def _parse_float(
    value: str | None, default: float, *, name: str, min_value: float, max_value: float
) -> float:
    if value is None or value.strip() == "":
        result = default
    else:
        try:
            result = float(value)
        except ValueError as exc:
            raise ConfigurationError(f"Invalid float for {name}: {value!r}") from exc
    if not min_value <= result <= max_value:
        raise ConfigurationError(
            f"{name} must be between {min_value} and {max_value}, got {result}"
        )
    return result


def _parse_int(
    value: str | None, default: int, *, name: str, min_value: int, max_value: int
) -> int:
    if value is None or value.strip() == "":
        result = default
    else:
        try:
            result = int(value)
        except ValueError as exc:
            raise ConfigurationError(f"Invalid integer for {name}: {value!r}") from exc
    if not min_value <= result <= max_value:
        raise ConfigurationError(
            f"{name} must be between {min_value} and {max_value}, got {result}"
        )
    return result


def _parse_expressions(value: str | None) -> tuple[ExpressionLabel, ...]:
    raw = value if value is not None and value.strip() else "smile,sad,scream,angry"
    labels: list[ExpressionLabel] = []
    for token in raw.split(","):
        name = token.strip().lower()
        if not name:
            continue
        try:
            labels.append(ExpressionLabel(name))
        except ValueError as exc:
            raise ConfigurationError(
                f"Unknown expression in ENABLED_EXPRESSIONS: {name!r}"
            ) from exc
    if not labels:
        raise ConfigurationError("ENABLED_EXPRESSIONS must include at least one expression")
    return tuple(labels)


def _resolve_path(raw: str, project_root: Path) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = project_root / path
    return path.resolve()


def _parse_literal(value: str | None, default: str, *, name: str, allowed: frozenset[str]) -> str:
    raw = (value if value is not None and value.strip() else default).strip().lower()
    if raw not in allowed:
        raise ConfigurationError(f"Invalid {name}: {raw!r}")
    return raw


def _parse_color(value: str | None, default: str) -> str:
    if value is None or value.strip() == "":
        return default
    raw = value.strip()
    if not raw.startswith("#"):
        raise ConfigurationError(f"Invalid color (expected #RRGGBB): {raw!r}")
    hex_digits = raw[1:]
    if len(hex_digits) != 6:
        raise ConfigurationError(f"Invalid color (expected #RRGGBB): {raw!r}")
    try:
        int(hex_digits, 16)
    except ValueError as exc:
        raise ConfigurationError(f"Invalid color (expected #RRGGBB): {raw!r}") from exc
    return f"#{hex_digits.upper()}"


@dataclass(frozen=True)
class Settings:
    """Central application settings loaded from environment variables."""

    app_name: str = APP_NAME
    app_version: str = __version__
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    camera_index: int = 0
    camera_width: int = 1280
    camera_height: int = 720
    camera_fps: int = 30
    camera_mirror: bool = True
    camera_backend: str = "auto"

    face_model_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "models" / "face_landmarker.task"
    )
    face_detection_confidence: float = 0.70
    face_presence_confidence: float = 0.70
    tracking_confidence: float = 0.70
    max_faces: int = 1

    ai_target_fps: int = 30
    enable_face_landmarks: bool = True
    enable_face_bounding_box: bool = True
    enable_blendshapes: bool = True
    enable_hand_tracking: bool = False

    enabled_expressions: tuple[ExpressionLabel, ...] = (
        ExpressionLabel.SMILE,
        ExpressionLabel.SAD,
        ExpressionLabel.SCREAM,
        ExpressionLabel.ANGRY,
    )
    expression_match_threshold: float = 0.80
    expression_hold_ms: int = 180
    expression_smoothing_window: int = 3
    expression_ambiguity_margin: float = 0.08

    smile_threshold: float = 0.45
    sad_threshold: float = 0.38
    scream_threshold: float = 0.48
    angry_threshold: float = 0.40

    enable_hybrid_expression_classifier: bool = True
    enable_target_aware_validation: bool = True
    enable_neutral_baseline: bool = True
    sad_mouth_frown_threshold: float = 0.25
    sad_inner_brow_threshold: float = 0.30
    sad_pout_threshold: float = 0.35
    sad_max_smile_activation: float = 0.25

    app_tagline: str = "Make a face. Make it count."
    app_icon_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "assets" / "branding" / "app_icon.svg"
    )
    app_logo_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "assets" / "branding" / "logo.svg"
    )
    ui_theme: str = "dark"
    enable_light_theme: bool = True
    enable_system_theme: bool = True
    ui_accent_color: str = "#7C5CFC"
    ui_background_color: str = "#0B0D12"
    ui_surface_color: str = "#131722"
    ui_primary_text_color: str = "#F8FAFC"
    ui_display_font: str = "Space Grotesk"
    ui_body_font: str = "Inter"
    ui_monospace_font: str = "JetBrains Mono"
    ui_font_scale: float = 1.0
    window_width: int = 1280
    window_height: int = 800
    window_min_width: int = 1024
    window_min_height: int = 640
    enable_fullscreen: bool = True
    start_fullscreen: bool = False
    remember_window_geometry: bool = True
    enable_presentation_mode: bool = True
    show_ai_match_score: bool = True
    show_fps: bool = True
    show_debug_panel: bool = False

    enable_telemetry: bool = False
    save_raw_video: bool = False
    save_face_images: bool = False
    require_capture_consent: bool = True

    log_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "storage" / "logs")
    log_file: Path = field(
        default_factory=lambda: PROJECT_ROOT / "storage" / "logs" / "reaction_paper.log"
    )
    project_root: Path = field(default_factory=lambda: PROJECT_ROOT)

    # Phase 2 — per-difficulty profiles
    easy_total_rounds: int = 4
    easy_round_duration_seconds: float = 5.0
    easy_match_threshold: float = 0.65
    easy_expression_hold_ms: int = 250
    easy_round_transition_ms: int = 800
    normal_total_rounds: int = 8
    normal_round_duration_seconds: float = 3.0
    normal_match_threshold: float = 0.80
    normal_expression_hold_ms: int = 180
    normal_round_transition_ms: int = 400
    hard_total_rounds: int = 12
    hard_round_duration_seconds: float = 1.5
    hard_match_threshold: float = 0.55
    hard_expression_hold_ms: int = 100
    hard_round_transition_ms: int = 80

    # Phase 2 — modes and player
    game_mode: str = "single_player"
    enable_single_player: bool = True
    enable_multiplayer: bool = True
    default_player_name: str = "Player 1"
    max_player_name_length: int = 30
    require_player_name: bool = True

    # Phase 2 — active game defaults (general; difficulty profile overrides at runtime)
    difficulty: str = "normal"
    total_rounds: int = 8
    round_duration_seconds: float = 3.0
    countdown_seconds: int = 3
    round_transition_ms: int = 400
    randomize_challenges: bool = True
    balanced_challenges: bool = True
    allow_consecutive_same_challenge: bool = False
    enable_countdown_every_round: bool = False
    enable_pre_round_countdown: bool = True
    enable_neutral_reset_between_rounds: bool = False
    enable_gameplay_watchdog: bool = True
    gameplay_watchdog_interval_ms: int = 100

    # Phase 2 — scoring
    correct_score: int = 100
    incorrect_score: int = 0
    timeout_score: int = 0
    enable_speed_bonus: bool = True
    max_speed_bonus: int = 50
    enable_streak_bonus: bool = True
    streak_bonus_interval: int = 3
    streak_bonus_points: int = 25
    minimum_score: int = 0

    # Phase 2 — gameplay tracking
    max_tracking_gap_ms: int = 250
    pause_on_face_lost: bool = False
    require_neutral_reset: bool = False
    neutral_reset_hold_ms: int = 200

    # Phase 2 — reaction capture
    enable_reaction_capture: bool = True
    capture_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "storage" / "captures")
    capture_format: str = "jpg"
    capture_quality: int = 85
    capture_face_padding: float = 0.25
    capture_correct_reactions: bool = True
    capture_incorrect_reactions: bool = True
    capture_timeout_reactions: bool = True
    capture_include_overlay: bool = False
    enable_continuous_reaction_capture: bool = True
    capture_interval_ms: int = 450
    max_captures_per_round_per_player: int = 12
    capture_min_frame_gap_ms: int = 100
    capture_failed_attempts: bool = True
    capture_score_similarity_threshold: float = 0.02

    # Phase 2 — session storage
    session_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "storage" / "sessions")
    save_session_results: bool = True
    session_format: str = "json"
    session_retention_days: int = 7

    # Phase 2 — gameplay UI
    show_countdown: bool = True
    show_score: bool = True
    show_streak: bool = True
    show_round_progress: bool = True
    show_expression_guide: bool = True
    show_reaction_preview: bool = True
    enable_pause: bool = True
    enable_sound: bool = False

    # Phase 3 — PDF reports (feature flags)
    enable_pdf_export: bool = True
    enable_pdf_preview: bool = True
    enable_report_history: bool = True
    enable_printing: bool = True
    enable_pdf_generation: bool = True
    pdf_after_each_round: bool = False
    pdf_after_game: bool = True
    pdf_generate_async: bool = True
    pdf_auto_open: bool = False
    pdf_filename_prefix: str = "Reaction_Paper"

    # Phase 3 — paper and storage
    pdf_page_size: str = "a4"
    pdf_orientation: str = "portrait"
    pdf_margin_top_mm: float = 12.0
    pdf_margin_bottom_mm: float = 12.0
    pdf_margin_left_mm: float = 12.0
    pdf_margin_right_mm: float = 12.0
    pdf_output_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "storage" / "reports")
    pdf_round_output_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / "storage" / "reports" / "rounds"
    )
    pdf_game_output_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / "storage" / "reports" / "games"
    )
    pdf_temp_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "storage" / "temp")
    pdf_metadata_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / "storage" / "report_metadata"
    )
    pdf_overwrite_existing: bool = False

    # Phase 3 — appearance
    pdf_template: str = "photobooth"
    pdf_theme: str = "light"
    pdf_primary_color: str = "#111827"
    pdf_accent_color: str = "#6366F1"
    pdf_background_color: str = "#FFFFFF"
    pdf_photos_per_page: int = 4
    pdf_show_page_number: bool = True
    pdf_show_branding: bool = True
    pdf_show_generated_date: bool = True
    pdf_show_watermark: bool = False

    # Phase 3 — report content
    pdf_include_images: bool = True
    pdf_include_player_name: bool = True
    pdf_include_difficulty: bool = True
    pdf_include_target_expression: bool = True
    pdf_include_detected_expression: bool = True
    pdf_include_match_score: bool = True
    pdf_include_reaction_time: bool = True
    pdf_include_round_score: bool = True
    pdf_include_total_score: bool = True
    pdf_include_success_rate: bool = True
    pdf_include_streak: bool = True
    pdf_include_result_status: bool = True

    # Phase 3 — image optimization
    pdf_image_dpi: int = 200
    pdf_image_quality: int = 90
    pdf_max_image_width: int = 1600
    pdf_max_image_height: int = 1600
    pdf_image_fit: str = "contain"
    pdf_image_background: str = "#F3F4F6"
    pdf_include_landmark_overlay: bool = False
    pdf_reaction_layout: str = "best_moments"

    # Phase 3 — preview
    pdf_preview_default_zoom: int = 100
    pdf_preview_min_zoom: int = 50
    pdf_preview_max_zoom: int = 200
    pdf_enable_page_navigation: bool = True

    # Phase 3 — privacy and retention
    pdf_allow_report_without_images: bool = True
    pdf_include_face_images_without_consent: bool = False
    enable_report_upload: bool = False
    delete_temp_reports: bool = True
    report_retention_days: int = 7
    enable_automatic_report_cleanup: bool = True
    keep_exported_reports: bool = True

    # Phase 2 — future features
    enable_leaderboard: bool = False

    # Phase 4 — multiplayer modes (ENABLE_MULTIPLAYER toggled true by default in .env)
    enable_multiplayer_competition: bool = True
    enable_online_multiplayer: bool = False
    multiplayer_mode: str = "local"
    multiplayer_camera_mode: str = "shared"
    multiplayer_min_players: int = 2
    multiplayer_max_players: int = 4
    multiplayer_default_players: int = 2
    single_player_max_faces: int = 1
    multiplayer_max_faces: int = 4
    multiplayer_detection_confidence: float = 0.70
    multiplayer_face_presence_confidence: float = 0.70
    multiplayer_tracking_confidence: float = 0.70
    multiplayer_ai_target_fps: int = 24
    enable_multi_face_tracking: bool = True
    tracking_method: str = "spatial"
    tracking_max_missed_frames: int = 15
    tracking_lost_timeout_ms: int = 1000
    tracking_reacquire_timeout_ms: int = 3000
    tracking_min_stable_frames: int = 5
    tracking_iou_threshold: float = 0.25
    tracking_max_center_distance: float = 0.15
    tracking_iou_weight: float = 0.60
    tracking_distance_weight: float = 0.40
    tracking_ambiguity_margin: float = 0.10
    player_assignment_mode: str = "left_to_right"
    enable_manual_player_assignment: bool = True
    enable_automatic_player_assignment: bool = True
    lock_player_assignment: bool = True
    allow_player_reassignment: bool = True
    allow_ambiguous_auto_reassignment: bool = False
    require_unique_player_names: bool = True
    require_all_players_visible: bool = True
    player_ready_hold_ms: int = 1500
    player_ready_min_face_size: float = 0.08
    player_ready_max_face_overlap: float = 0.15
    player_ready_require_neutral: bool = False
    multiplayer_match_threshold: float = 0.80
    multiplayer_expression_hold_ms: int = 500
    multiplayer_smoothing_window: int = 5
    reset_validation_on_track_lost: bool = True
    reset_validation_on_reassignment: bool = True
    multiplayer_camera_width: int = 1280
    multiplayer_camera_height: int = 720
    multiplayer_camera_fps: int = 30
    multiplayer_camera_mirror: bool = True
    player_1_color: str = "#6366F1"
    player_2_color: str = "#10B981"
    player_3_color: str = "#F59E0B"
    player_4_color: str = "#EC4899"
    enable_multiplayer_capture_test: bool = True
    require_individual_capture_consent: bool = True
    multiplayer_capture_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / "storage" / "captures" / "multiplayer"
    )
    multiplayer_capture_face_padding: float = 0.20
    multiplayer_capture_quality: int = 95
    capture_multiple_faces_in_single_image: bool = False
    show_player_bounding_boxes: bool = True
    show_player_names: bool = True
    show_player_track_ids: bool = False
    show_player_landmarks: bool = True
    show_individual_match_scores: bool = True
    show_player_tracking_status: bool = True
    show_player_ready_status: bool = True
    show_multiplayer_debug_panel: bool = True
    enable_multiplayer_scoring: bool = True
    enable_multiplayer_leaderboard: bool = True
    enable_multiplayer_pdf_export: bool = True

    # Phase 5 — competitive game modes and configuration
    multiplayer_default_game_mode: str = "reaction_race"
    enable_reaction_race: bool = True
    enable_reaction_survival: bool = True
    require_all_players_ready: bool = True
    multiplayer_difficulty: str = "normal"
    multiplayer_total_rounds: int = 8
    multiplayer_round_duration_seconds: float = 5.0
    multiplayer_countdown_seconds: int = 3
    multiplayer_round_transition_ms: int = 2000
    multiplayer_shared_challenges: bool = True
    multiplayer_balanced_challenges: bool = True
    multiplayer_allow_consecutive_duplicates: bool = False
    multiplayer_require_neutral_reset: bool = True
    multiplayer_neutral_hold_ms: int = 200
    multiplayer_max_tracking_gap_ms: int = 250
    multiplayer_correct_score: int = 100
    multiplayer_incorrect_score: int = 0
    multiplayer_timeout_score: int = 0
    multiplayer_enable_speed_bonus: bool = True
    multiplayer_max_speed_bonus: int = 50
    multiplayer_enable_streak_bonus: bool = True
    multiplayer_streak_interval: int = 3
    multiplayer_streak_bonus_points: int = 25
    multiplayer_enable_first_reaction_bonus: bool = False
    multiplayer_first_reaction_bonus: int = 20
    survival_starting_lives: int = 3
    survival_max_rounds: int = 20
    survival_min_round_duration_seconds: float = 2.0
    survival_enable_progressive_difficulty: bool = True
    survival_difficulty_interval: int = 4
    survival_time_reduction_seconds: float = 0.5
    survival_allow_eliminated_player_return: bool = False
    multiplayer_ranking_primary: str = "total_score"
    multiplayer_ranking_secondary: str = "correct_reactions"
    multiplayer_ranking_tertiary: str = "average_reaction_time"
    multiplayer_allow_tied_winners: bool = True
    multiplayer_reaction_tie_tolerance_ms: int = 50
    multiplayer_pause_on_camera_error: bool = True
    multiplayer_pause_on_tracking_ambiguity: bool = True
    multiplayer_tracking_grace_period_ms: int = 1000
    multiplayer_max_recovery_seconds: int = 10
    multiplayer_max_automatic_pauses_per_round: int = 2
    multiplayer_allow_manual_reassignment: bool = True
    multiplayer_restart_invalidated_round: bool = True
    multiplayer_enable_reaction_capture: bool = True
    multiplayer_capture_correct_reactions: bool = True
    multiplayer_capture_failed_reactions: bool = True
    multiplayer_capture_timeout_reactions: bool = True
    multiplayer_pdf_enabled: bool = True
    multiplayer_pdf_after_each_round: bool = True
    multiplayer_pdf_after_game: bool = True
    multiplayer_pdf_individual_reports: bool = True
    multiplayer_pdf_group_report: bool = True
    multiplayer_pdf_winner_summary: bool = True
    multiplayer_pdf_page_size: str = "a4"
    multiplayer_pdf_orientation: str = "portrait"
    multiplayer_pdf_template: str = "photobooth"
    multiplayer_pdf_photos_per_page: int = 4
    multiplayer_pdf_output_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / "storage" / "reports" / "multiplayer"
    )
    multiplayer_pdf_include_rankings: bool = True
    multiplayer_pdf_include_player_scores: bool = True
    multiplayer_pdf_include_reaction_times: bool = True
    multiplayer_pdf_include_authorized_images: bool = True
    enable_multiplayer_history: bool = True
    multiplayer_database_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "storage" / "database" / "reaction_paper.db"
    )
    multiplayer_session_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / "storage" / "sessions" / "multiplayer"
    )
    multiplayer_history_retention_days: int = 30
    show_live_multiplayer_rankings: bool = True
    show_player_scores: bool = True
    show_player_streaks: bool = True
    show_player_reaction_status: bool = True
    show_player_reaction_time: bool = True
    show_player_lives: bool = True
    show_winner_podium: bool = True
    show_round_results: bool = True

    # Phase 6 — motion and celebration
    enable_animations: bool = True
    enable_screen_transitions: bool = True
    enable_countdown_animation: bool = True
    enable_score_animation: bool = True
    enable_combo_animation: bool = True
    enable_confetti: bool = True
    enable_celebration_effects: bool = True
    enable_camera_feedback_effects: bool = True
    animation_duration_ms: int = 250
    screen_transition_ms: int = 300
    score_animation_ms: int = 500
    countdown_animation_ms: int = 800
    confetti_duration_ms: int = 3000
    max_confetti_particles: int = 80
    animation_target_fps: int = 60

    # Phase 6 — audio
    enable_audio: bool = False
    enable_sound_effects: bool = True
    enable_background_music: bool = True
    master_volume: float = 0.70
    music_volume: float = 0.85
    sfx_volume: float = 0.80
    sound_asset_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "assets" / "sounds")
    music_asset_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "assets" / "music")
    background_music_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "assets" / "music" / "witch_doctor.mp3"
    )
    background_music_title: str = "Witch Doctor"
    music_start_on_game_begin: bool = True
    music_stop_on_game_end: bool = True
    music_loop: bool = True
    music_start_offset_ms: int = 0
    music_fade_in_on_start: bool = False
    music_fade_out_on_stop: bool = False
    music_fade_in_ms: int = 500
    music_fade_out_ms: int = 500
    enable_rhythm_mode: bool = False
    rhythm_mode_default: bool = False
    music_bpm: float = 0.0
    beat_offset_ms: int = 0
    easy_beats_per_challenge: int = 8
    normal_beats_per_challenge: int = 4
    hard_beats_per_challenge: int = 2

    # Phase 6 — gameplay feedback (non-duplicated show flags)
    enable_camera_border_feedback: bool = True
    show_expression_hold_progress: bool = True
    show_animated_scores: bool = True
    show_combo_indicator: bool = True
    show_speed_bonus: bool = True
    show_streak_bonus: bool = True
    show_reaction_capture_flash: bool = True
    show_dynamic_leaderboard: bool = True
    show_player_avatars: bool = True
    show_player_color_identifiers: bool = True
    show_winner_celebration: bool = True

    # Phase 6 — accessibility
    enable_keyboard_navigation: bool = True
    enable_reduced_motion: bool = False
    enable_high_contrast_mode: bool = False
    enable_colorblind_friendly_mode: bool = False
    enable_visual_sound_indicators: bool = True
    enable_flash_effects: bool = False
    enable_accessibility_labels: bool = True

    # Phase 6 — onboarding
    enable_onboarding: bool = True
    show_first_launch_tutorial: bool = True
    enable_how_to_play: bool = True

    # Phase 6 — PDF experience
    enable_enhanced_pdf_preview: bool = True
    enable_report_template_selector: bool = True
    enable_report_thumbnails: bool = True
    enable_quick_pdf_export: bool = True

    # Phase 6 — persisted UI preferences
    save_user_preferences: bool = True
    preferences_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "storage" / "preferences" / "ui_settings.json"
    )

    enable_advanced_animations: bool = False
    enable_cloud_sync: bool = False

    # Phase 7 — packaging, performance, and reliability
    storage_mode: str = "project"
    enable_adaptive_ai_fps: bool = False
    ai_min_processing_fps: int = 12
    ai_max_processing_fps: int = 30
    ai_max_result_age_ms: int = 150
    ai_drop_stale_frames: bool = True
    enable_expression_calibration: bool = False
    enable_expression_hysteresis: bool = False
    expression_hysteresis_exit_delta: float = 0.05
    enable_session_recovery: bool = False
    enable_atomic_session_writes: bool = True
    enable_database_integrity_check: bool = True
    enable_local_crash_reports: bool = False
    enable_health_check: bool = False
    enable_performance_monitor: bool = False

    def difficulty_config(self, level: DifficultyLevel) -> DifficultyConfig:
        """Resolve a ``DifficultyConfig`` for the given level."""
        from src.game.difficulty import DifficultyConfig

        return DifficultyConfig.from_level(level, self)

    def expression_threshold(self, label: ExpressionLabel) -> float:
        mapping = {
            ExpressionLabel.SMILE: self.smile_threshold,
            ExpressionLabel.SAD: self.sad_threshold,
            ExpressionLabel.SCREAM: self.scream_threshold,
            ExpressionLabel.ANGRY: self.angry_threshold,
        }
        if label not in mapping:
            raise ConfigurationError(f"No threshold configured for {label}")
        return mapping[label]

    @classmethod
    def load(
        cls,
        env_file: Path | None = None,
        *,
        project_root: Path | None = None,
        environ: dict[str, str] | None = None,
    ) -> Settings:
        root = (project_root or PROJECT_ROOT).resolve()
        dotenv_path = env_file if env_file is not None else root / ".env"

        if environ is None:
            if dotenv_path.is_file():
                load_dotenv(dotenv_path, override=False)
            source = dict(os.environ)
        else:
            source = dict(environ)

        def get(key: str) -> str | None:
            return source.get(key)

        log_level = (get("LOG_LEVEL") or "INFO").upper()
        if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ConfigurationError(f"Invalid LOG_LEVEL: {log_level}")

        face_model_raw = get("FACE_MODEL_PATH") or "models/face_landmarker.task"
        log_dir_raw = get("LOG_DIR") or "storage/logs"
        log_file_raw = get("LOG_FILE") or "storage/logs/reaction_paper.log"
        capture_dir_raw = get("CAPTURE_DIR") or "storage/captures"
        session_dir_raw = get("SESSION_DIR") or "storage/sessions"
        pdf_output_dir_raw = get("PDF_OUTPUT_DIR") or "storage/reports"
        pdf_round_output_dir_raw = get("PDF_ROUND_OUTPUT_DIR") or "storage/reports/rounds"
        pdf_game_output_dir_raw = get("PDF_GAME_OUTPUT_DIR") or "storage/reports/games"
        pdf_temp_dir_raw = get("PDF_TEMP_DIR") or "storage/temp"
        pdf_metadata_dir_raw = get("PDF_METADATA_DIR") or "storage/report_metadata"
        mp_pdf_output_dir_raw = get("MULTIPLAYER_PDF_OUTPUT_DIR") or "storage/reports/multiplayer"
        mp_session_dir_raw = get("MULTIPLAYER_SESSION_DIR") or "storage/sessions/multiplayer"
        mp_database_path_raw = (
            get("MULTIPLAYER_DATABASE_PATH") or "storage/database/reaction_paper.db"
        )
        app_icon_raw = get("APP_ICON_PATH") or "assets/branding/app_icon.svg"
        app_logo_raw = get("APP_LOGO_PATH") or "assets/branding/logo.svg"
        sound_asset_raw = get("SOUND_ASSET_DIR") or "assets/sounds"
        music_asset_raw = get("MUSIC_ASSET_DIR") or "assets/music"
        background_music_raw = get("BACKGROUND_MUSIC_PATH") or "assets/music/witch_doctor.mp3"
        preferences_path_raw = get("PREFERENCES_PATH") or "storage/preferences/ui_settings.json"
        _ranking_metric_allowed = frozenset(
            {"total_score", "correct_reactions", "average_reaction_time"}
        )

        sound_raw = get("ENABLE_SOUND")
        audio_raw = get("ENABLE_AUDIO")
        if sound_raw is not None and sound_raw.strip() != "":
            enable_sound_val = _parse_bool(sound_raw, False)
            enable_audio_val = (
                _parse_bool(audio_raw, enable_sound_val)
                if audio_raw is not None and audio_raw.strip() != ""
                else enable_sound_val
            )
        elif audio_raw is not None and audio_raw.strip() != "":
            enable_audio_val = _parse_bool(audio_raw, False)
            enable_sound_val = enable_audio_val
        else:
            enable_sound_val = False
            enable_audio_val = False

        enable_animations_val = _parse_bool(get("ENABLE_ANIMATIONS"), True)
        _storage_mode_allowed = frozenset({"project", "user_data"})

        instance = cls(
            app_name=get("APP_NAME") or APP_NAME,
            app_version=get("APP_VERSION") or __version__,
            app_env=get("APP_ENV") or "development",
            debug=_parse_bool(get("DEBUG"), True),
            log_level=log_level,
            camera_index=_parse_int(
                get("CAMERA_INDEX"), 0, name="CAMERA_INDEX", min_value=0, max_value=16
            ),
            camera_width=_parse_int(
                get("CAMERA_WIDTH"), 1280, name="CAMERA_WIDTH", min_value=160, max_value=7680
            ),
            camera_height=_parse_int(
                get("CAMERA_HEIGHT"), 720, name="CAMERA_HEIGHT", min_value=120, max_value=4320
            ),
            camera_fps=_parse_int(
                get("CAMERA_FPS"), 30, name="CAMERA_FPS", min_value=1, max_value=120
            ),
            camera_mirror=_parse_bool(get("CAMERA_MIRROR"), True),
            camera_backend=(get("CAMERA_BACKEND") or "auto").lower(),
            face_model_path=_resolve_path(face_model_raw, root),
            face_detection_confidence=_parse_float(
                get("FACE_DETECTION_CONFIDENCE"),
                0.70,
                name="FACE_DETECTION_CONFIDENCE",
                min_value=0.0,
                max_value=1.0,
            ),
            face_presence_confidence=_parse_float(
                get("FACE_PRESENCE_CONFIDENCE"),
                0.70,
                name="FACE_PRESENCE_CONFIDENCE",
                min_value=0.0,
                max_value=1.0,
            ),
            tracking_confidence=_parse_float(
                get("TRACKING_CONFIDENCE"),
                0.70,
                name="TRACKING_CONFIDENCE",
                min_value=0.0,
                max_value=1.0,
            ),
            max_faces=_parse_int(get("MAX_FACES"), 1, name="MAX_FACES", min_value=1, max_value=4),
            ai_target_fps=_parse_int(
                get("AI_TARGET_FPS"), 30, name="AI_TARGET_FPS", min_value=1, max_value=60
            ),
            enable_face_landmarks=_parse_bool(get("ENABLE_FACE_LANDMARKS"), True),
            enable_face_bounding_box=_parse_bool(get("ENABLE_FACE_BOUNDING_BOX"), True),
            enable_blendshapes=_parse_bool(get("ENABLE_BLENDSHAPES"), True),
            enable_hand_tracking=_parse_bool(get("ENABLE_HAND_TRACKING"), False),
            enabled_expressions=_parse_expressions(get("ENABLED_EXPRESSIONS")),
            expression_match_threshold=_parse_float(
                get("EXPRESSION_MATCH_THRESHOLD"),
                0.80,
                name="EXPRESSION_MATCH_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            expression_hold_ms=_parse_int(
                get("EXPRESSION_HOLD_MS"),
                180,
                name="EXPRESSION_HOLD_MS",
                min_value=0,
                max_value=10_000,
            ),
            expression_smoothing_window=_parse_int(
                get("EXPRESSION_SMOOTHING_WINDOW"),
                3,
                name="EXPRESSION_SMOOTHING_WINDOW",
                min_value=1,
                max_value=60,
            ),
            expression_ambiguity_margin=_parse_float(
                get("EXPRESSION_AMBIGUITY_MARGIN"),
                0.08,
                name="EXPRESSION_AMBIGUITY_MARGIN",
                min_value=0.0,
                max_value=1.0,
            ),
            smile_threshold=_parse_float(
                get("SMILE_THRESHOLD"), 0.45, name="SMILE_THRESHOLD", min_value=0.0, max_value=1.0
            ),
            sad_threshold=_parse_float(
                get("SAD_THRESHOLD"), 0.38, name="SAD_THRESHOLD", min_value=0.0, max_value=1.0
            ),
            scream_threshold=_parse_float(
                get("SCREAM_THRESHOLD"), 0.48, name="SCREAM_THRESHOLD", min_value=0.0, max_value=1.0
            ),
            angry_threshold=_parse_float(
                get("ANGRY_THRESHOLD"), 0.40, name="ANGRY_THRESHOLD", min_value=0.0, max_value=1.0
            ),
            enable_hybrid_expression_classifier=_parse_bool(
                get("ENABLE_HYBRID_EXPRESSION_CLASSIFIER"), True
            ),
            enable_target_aware_validation=_parse_bool(
                get("ENABLE_TARGET_AWARE_VALIDATION"), True
            ),
            enable_neutral_baseline=_parse_bool(get("ENABLE_NEUTRAL_BASELINE"), True),
            sad_mouth_frown_threshold=_parse_float(
                get("SAD_MOUTH_FROWN_THRESHOLD"),
                0.25,
                name="SAD_MOUTH_FROWN_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            sad_inner_brow_threshold=_parse_float(
                get("SAD_INNER_BROW_THRESHOLD"),
                0.30,
                name="SAD_INNER_BROW_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            sad_pout_threshold=_parse_float(
                get("SAD_POUT_THRESHOLD"),
                0.35,
                name="SAD_POUT_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            sad_max_smile_activation=_parse_float(
                get("SAD_MAX_SMILE_ACTIVATION"),
                0.25,
                name="SAD_MAX_SMILE_ACTIVATION",
                min_value=0.0,
                max_value=1.0,
            ),
            app_tagline=get("APP_TAGLINE") or "Make a face. Make it count.",
            app_icon_path=_resolve_path(app_icon_raw, root),
            app_logo_path=_resolve_path(app_logo_raw, root),
            ui_theme=_parse_literal(
                get("UI_THEME"),
                "dark",
                name="UI_THEME",
                allowed=frozenset({"dark", "light", "system"}),
            ),
            enable_light_theme=_parse_bool(get("ENABLE_LIGHT_THEME"), True),
            enable_system_theme=_parse_bool(get("ENABLE_SYSTEM_THEME"), True),
            ui_accent_color=_parse_color(get("UI_ACCENT_COLOR"), "#7C5CFC"),
            ui_background_color=_parse_color(get("UI_BACKGROUND_COLOR"), "#0B0D12"),
            ui_surface_color=_parse_color(get("UI_SURFACE_COLOR"), "#131722"),
            ui_primary_text_color=_parse_color(get("UI_PRIMARY_TEXT_COLOR"), "#F8FAFC"),
            ui_display_font=get("UI_DISPLAY_FONT") or "Space Grotesk",
            ui_body_font=get("UI_BODY_FONT") or "Inter",
            ui_monospace_font=get("UI_MONOSPACE_FONT") or "JetBrains Mono",
            ui_font_scale=_parse_float(
                get("UI_FONT_SCALE"),
                1.0,
                name="UI_FONT_SCALE",
                min_value=0.5,
                max_value=2.0,
            ),
            window_width=_parse_int(
                get("WINDOW_WIDTH"), 1280, name="WINDOW_WIDTH", min_value=640, max_value=3840
            ),
            window_height=_parse_int(
                get("WINDOW_HEIGHT"), 800, name="WINDOW_HEIGHT", min_value=480, max_value=2160
            ),
            window_min_width=_parse_int(
                get("WINDOW_MIN_WIDTH"),
                1024,
                name="WINDOW_MIN_WIDTH",
                min_value=640,
                max_value=3840,
            ),
            window_min_height=_parse_int(
                get("WINDOW_MIN_HEIGHT"),
                640,
                name="WINDOW_MIN_HEIGHT",
                min_value=480,
                max_value=2160,
            ),
            enable_fullscreen=_parse_bool(get("ENABLE_FULLSCREEN"), True),
            start_fullscreen=_parse_bool(get("START_FULLSCREEN"), False),
            remember_window_geometry=_parse_bool(get("REMEMBER_WINDOW_GEOMETRY"), True),
            enable_presentation_mode=_parse_bool(get("ENABLE_PRESENTATION_MODE"), True),
            show_ai_match_score=_parse_bool(get("SHOW_AI_MATCH_SCORE"), True),
            show_fps=_parse_bool(get("SHOW_FPS"), True),
            show_debug_panel=_parse_bool(get("SHOW_DEBUG_PANEL"), False),
            enable_telemetry=_parse_bool(get("ENABLE_TELEMETRY"), False),
            save_raw_video=_parse_bool(get("SAVE_RAW_VIDEO"), False),
            save_face_images=_parse_bool(get("SAVE_FACE_IMAGES"), False),
            require_capture_consent=_parse_bool(get("REQUIRE_CAPTURE_CONSENT"), True),
            log_dir=_resolve_path(log_dir_raw, root),
            log_file=_resolve_path(log_file_raw, root),
            project_root=root,
            easy_total_rounds=_parse_int(
                get("EASY_TOTAL_ROUNDS"), 4, name="EASY_TOTAL_ROUNDS", min_value=1, max_value=100
            ),
            easy_round_duration_seconds=_parse_float(
                get("EASY_ROUND_DURATION_SECONDS"),
                5.0,
                name="EASY_ROUND_DURATION_SECONDS",
                min_value=1.0,
                max_value=120.0,
            ),
            easy_match_threshold=_parse_float(
                get("EASY_MATCH_THRESHOLD"),
                0.65,
                name="EASY_MATCH_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            easy_expression_hold_ms=_parse_int(
                get("EASY_EXPRESSION_HOLD_MS"),
                250,
                name="EASY_EXPRESSION_HOLD_MS",
                min_value=0,
                max_value=10_000,
            ),
            easy_round_transition_ms=_parse_int(
                get("EASY_ROUND_TRANSITION_MS"),
                800,
                name="EASY_ROUND_TRANSITION_MS",
                min_value=0,
                max_value=30_000,
            ),
            normal_total_rounds=_parse_int(
                get("NORMAL_TOTAL_ROUNDS"),
                8,
                name="NORMAL_TOTAL_ROUNDS",
                min_value=1,
                max_value=100,
            ),
            normal_round_duration_seconds=_parse_float(
                get("NORMAL_ROUND_DURATION_SECONDS"),
                3.0,
                name="NORMAL_ROUND_DURATION_SECONDS",
                min_value=1.0,
                max_value=120.0,
            ),
            normal_match_threshold=_parse_float(
                get("NORMAL_MATCH_THRESHOLD"),
                0.80,
                name="NORMAL_MATCH_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            normal_expression_hold_ms=_parse_int(
                get("NORMAL_EXPRESSION_HOLD_MS"),
                180,
                name="NORMAL_EXPRESSION_HOLD_MS",
                min_value=0,
                max_value=10_000,
            ),
            normal_round_transition_ms=_parse_int(
                get("NORMAL_ROUND_TRANSITION_MS"),
                400,
                name="NORMAL_ROUND_TRANSITION_MS",
                min_value=0,
                max_value=30_000,
            ),
            hard_total_rounds=_parse_int(
                get("HARD_TOTAL_ROUNDS"), 12, name="HARD_TOTAL_ROUNDS", min_value=1, max_value=100
            ),
            hard_round_duration_seconds=_parse_float(
                get("HARD_ROUND_DURATION_SECONDS"),
                1.5,
                name="HARD_ROUND_DURATION_SECONDS",
                min_value=1.0,
                max_value=120.0,
            ),
            hard_match_threshold=_parse_float(
                get("HARD_MATCH_THRESHOLD"),
                0.55,
                name="HARD_MATCH_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            hard_expression_hold_ms=_parse_int(
                get("HARD_EXPRESSION_HOLD_MS"),
                100,
                name="HARD_EXPRESSION_HOLD_MS",
                min_value=0,
                max_value=10_000,
            ),
            hard_round_transition_ms=_parse_int(
                get("HARD_ROUND_TRANSITION_MS"),
                80,
                name="HARD_ROUND_TRANSITION_MS",
                min_value=0,
                max_value=30_000,
            ),
            game_mode=_parse_literal(
                get("GAME_MODE"),
                "single_player",
                name="GAME_MODE",
                allowed=frozenset({"single_player", "multiplayer"}),
            ),
            enable_single_player=_parse_bool(get("ENABLE_SINGLE_PLAYER"), True),
            enable_multiplayer=_parse_bool(get("ENABLE_MULTIPLAYER"), True),
            default_player_name=get("DEFAULT_PLAYER_NAME") or "Player 1",
            max_player_name_length=_parse_int(
                get("MAX_PLAYER_NAME_LENGTH"),
                30,
                name="MAX_PLAYER_NAME_LENGTH",
                min_value=1,
                max_value=100,
            ),
            require_player_name=_parse_bool(get("REQUIRE_PLAYER_NAME"), True),
            difficulty=_parse_literal(
                get("DIFFICULTY"),
                "normal",
                name="DIFFICULTY",
                allowed=frozenset({"easy", "normal", "hard"}),
            ),
            total_rounds=_parse_int(
                get("TOTAL_ROUNDS"), 8, name="TOTAL_ROUNDS", min_value=1, max_value=100
            ),
            round_duration_seconds=_parse_float(
                get("ROUND_DURATION_SECONDS"),
                3.0,
                name="ROUND_DURATION_SECONDS",
                min_value=1.0,
                max_value=120.0,
            ),
            countdown_seconds=_parse_int(
                get("COUNTDOWN_SECONDS"), 3, name="COUNTDOWN_SECONDS", min_value=0, max_value=30
            ),
            round_transition_ms=_parse_int(
                get("ROUND_TRANSITION_MS"),
                400,
                name="ROUND_TRANSITION_MS",
                min_value=0,
                max_value=30_000,
            ),
            randomize_challenges=_parse_bool(get("RANDOMIZE_CHALLENGES"), True),
            balanced_challenges=_parse_bool(get("BALANCED_CHALLENGES"), True),
            allow_consecutive_same_challenge=_parse_bool(
                get("ALLOW_CONSECUTIVE_SAME_CHALLENGE"), False
            ),
            enable_countdown_every_round=_parse_bool(get("ENABLE_COUNTDOWN_EVERY_ROUND"), False),
            enable_pre_round_countdown=_parse_bool(get("ENABLE_PRE_ROUND_COUNTDOWN"), True),
            enable_gameplay_watchdog=_parse_bool(get("ENABLE_GAMEPLAY_WATCHDOG"), True),
            gameplay_watchdog_interval_ms=_parse_int(
                get("GAMEPLAY_WATCHDOG_INTERVAL_MS"),
                100,
                name="GAMEPLAY_WATCHDOG_INTERVAL_MS",
                min_value=16,
                max_value=2000,
            ),
            enable_neutral_reset_between_rounds=_parse_bool(
                get("ENABLE_NEUTRAL_RESET_BETWEEN_ROUNDS"), False
            ),
            correct_score=_parse_int(
                get("CORRECT_SCORE"), 100, name="CORRECT_SCORE", min_value=0, max_value=10_000
            ),
            incorrect_score=_parse_int(
                get("INCORRECT_SCORE"), 0, name="INCORRECT_SCORE", min_value=0, max_value=10_000
            ),
            timeout_score=_parse_int(
                get("TIMEOUT_SCORE"), 0, name="TIMEOUT_SCORE", min_value=0, max_value=10_000
            ),
            enable_speed_bonus=_parse_bool(get("ENABLE_SPEED_BONUS"), True),
            max_speed_bonus=_parse_int(
                get("MAX_SPEED_BONUS"), 50, name="MAX_SPEED_BONUS", min_value=0, max_value=10_000
            ),
            enable_streak_bonus=_parse_bool(get("ENABLE_STREAK_BONUS"), True),
            streak_bonus_interval=_parse_int(
                get("STREAK_BONUS_INTERVAL"),
                3,
                name="STREAK_BONUS_INTERVAL",
                min_value=1,
                max_value=100,
            ),
            streak_bonus_points=_parse_int(
                get("STREAK_BONUS_POINTS"),
                25,
                name="STREAK_BONUS_POINTS",
                min_value=0,
                max_value=10_000,
            ),
            minimum_score=_parse_int(
                get("MINIMUM_SCORE"), 0, name="MINIMUM_SCORE", min_value=0, max_value=10_000
            ),
            max_tracking_gap_ms=_parse_int(
                get("MAX_TRACKING_GAP_MS"),
                250,
                name="MAX_TRACKING_GAP_MS",
                min_value=0,
                max_value=10_000,
            ),
            pause_on_face_lost=_parse_bool(get("PAUSE_ON_FACE_LOST"), False),
            require_neutral_reset=_parse_bool(get("REQUIRE_NEUTRAL_RESET"), False),
            neutral_reset_hold_ms=_parse_int(
                get("NEUTRAL_RESET_HOLD_MS"),
                200,
                name="NEUTRAL_RESET_HOLD_MS",
                min_value=0,
                max_value=10_000,
            ),
            enable_reaction_capture=_parse_bool(get("ENABLE_REACTION_CAPTURE"), True),
            capture_dir=_resolve_path(capture_dir_raw, root),
            capture_format=_parse_literal(
                get("CAPTURE_FORMAT"),
                "jpg",
                name="CAPTURE_FORMAT",
                allowed=frozenset({"jpg", "jpeg", "png", "webp"}),
            ),
            capture_quality=_parse_int(
                get("CAPTURE_QUALITY"), 85, name="CAPTURE_QUALITY", min_value=1, max_value=100
            ),
            capture_face_padding=_parse_float(
                get("CAPTURE_FACE_PADDING"),
                0.25,
                name="CAPTURE_FACE_PADDING",
                min_value=0.0,
                max_value=1.0,
            ),
            capture_correct_reactions=_parse_bool(get("CAPTURE_CORRECT_REACTIONS"), True),
            capture_incorrect_reactions=_parse_bool(get("CAPTURE_INCORRECT_REACTIONS"), True),
            capture_timeout_reactions=_parse_bool(get("CAPTURE_TIMEOUT_REACTIONS"), True),
            capture_include_overlay=_parse_bool(get("CAPTURE_INCLUDE_OVERLAY"), False),
            enable_continuous_reaction_capture=_parse_bool(
                get("ENABLE_CONTINUOUS_REACTION_CAPTURE"), True
            ),
            capture_interval_ms=_parse_int(
                get("CAPTURE_INTERVAL_MS"),
                450,
                name="CAPTURE_INTERVAL_MS",
                min_value=50,
                max_value=10_000,
            ),
            max_captures_per_round_per_player=_parse_int(
                get("MAX_CAPTURES_PER_ROUND_PER_PLAYER"),
                12,
                name="MAX_CAPTURES_PER_ROUND_PER_PLAYER",
                min_value=1,
                max_value=200,
            ),
            capture_min_frame_gap_ms=_parse_int(
                get("CAPTURE_MIN_FRAME_GAP_MS"),
                100,
                name="CAPTURE_MIN_FRAME_GAP_MS",
                min_value=0,
                max_value=10_000,
            ),
            capture_failed_attempts=_parse_bool(get("CAPTURE_FAILED_ATTEMPTS"), True),
            capture_score_similarity_threshold=_parse_float(
                get("CAPTURE_SCORE_SIMILARITY_THRESHOLD"),
                0.02,
                name="CAPTURE_SCORE_SIMILARITY_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            session_dir=_resolve_path(session_dir_raw, root),
            save_session_results=_parse_bool(get("SAVE_SESSION_RESULTS"), True),
            session_format=_parse_literal(
                get("SESSION_FORMAT"),
                "json",
                name="SESSION_FORMAT",
                allowed=frozenset({"json"}),
            ),
            session_retention_days=_parse_int(
                get("SESSION_RETENTION_DAYS"),
                7,
                name="SESSION_RETENTION_DAYS",
                min_value=0,
                max_value=3650,
            ),
            show_countdown=_parse_bool(get("SHOW_COUNTDOWN"), True),
            show_score=_parse_bool(get("SHOW_SCORE"), True),
            show_streak=_parse_bool(get("SHOW_STREAK"), True),
            show_round_progress=_parse_bool(get("SHOW_ROUND_PROGRESS"), True),
            show_expression_guide=_parse_bool(get("SHOW_EXPRESSION_GUIDE"), True),
            show_reaction_preview=_parse_bool(get("SHOW_REACTION_PREVIEW"), True),
            enable_pause=_parse_bool(get("ENABLE_PAUSE"), True),
            enable_sound=enable_sound_val,
            enable_audio=enable_audio_val,
            enable_pdf_export=(pdf_export := _parse_bool(get("ENABLE_PDF_EXPORT"), True)),
            enable_pdf_preview=_parse_bool(get("ENABLE_PDF_PREVIEW"), True),
            enable_report_history=_parse_bool(get("ENABLE_REPORT_HISTORY"), True),
            enable_printing=_parse_bool(get("ENABLE_PRINTING"), True),
            enable_pdf_generation=_parse_bool(get("ENABLE_PDF_GENERATION"), pdf_export),
            pdf_after_each_round=_parse_bool(get("PDF_AFTER_EACH_ROUND"), False),
            pdf_after_game=_parse_bool(get("PDF_AFTER_GAME"), True),
            pdf_generate_async=_parse_bool(get("PDF_GENERATE_ASYNC"), True),
            pdf_auto_open=_parse_bool(get("PDF_AUTO_OPEN"), False),
            pdf_filename_prefix=get("PDF_FILENAME_PREFIX") or "Reaction_Paper",
            pdf_page_size=_parse_literal(
                get("PDF_PAGE_SIZE"),
                "a4",
                name="PDF_PAGE_SIZE",
                allowed=frozenset({"a4"}),
            ),
            pdf_orientation=_parse_literal(
                get("PDF_ORIENTATION"),
                "portrait",
                name="PDF_ORIENTATION",
                allowed=frozenset({"portrait", "landscape"}),
            ),
            pdf_margin_top_mm=_parse_float(
                get("PDF_MARGIN_TOP_MM"),
                12.0,
                name="PDF_MARGIN_TOP_MM",
                min_value=0.0,
                max_value=50.0,
            ),
            pdf_margin_bottom_mm=_parse_float(
                get("PDF_MARGIN_BOTTOM_MM"),
                12.0,
                name="PDF_MARGIN_BOTTOM_MM",
                min_value=0.0,
                max_value=50.0,
            ),
            pdf_margin_left_mm=_parse_float(
                get("PDF_MARGIN_LEFT_MM"),
                12.0,
                name="PDF_MARGIN_LEFT_MM",
                min_value=0.0,
                max_value=50.0,
            ),
            pdf_margin_right_mm=_parse_float(
                get("PDF_MARGIN_RIGHT_MM"),
                12.0,
                name="PDF_MARGIN_RIGHT_MM",
                min_value=0.0,
                max_value=50.0,
            ),
            pdf_output_dir=_resolve_path(pdf_output_dir_raw, root),
            pdf_round_output_dir=_resolve_path(pdf_round_output_dir_raw, root),
            pdf_game_output_dir=_resolve_path(pdf_game_output_dir_raw, root),
            pdf_temp_dir=_resolve_path(pdf_temp_dir_raw, root),
            pdf_metadata_dir=_resolve_path(pdf_metadata_dir_raw, root),
            pdf_overwrite_existing=_parse_bool(get("PDF_OVERWRITE_EXISTING"), False),
            pdf_template=_parse_literal(
                get("PDF_TEMPLATE"),
                "photobooth",
                name="PDF_TEMPLATE",
                allowed=frozenset({"photobooth", "classic", "minimal"}),
            ),
            pdf_theme=_parse_literal(
                get("PDF_THEME"),
                "light",
                name="PDF_THEME",
                allowed=frozenset({"light", "dark"}),
            ),
            pdf_primary_color=_parse_color(get("PDF_PRIMARY_COLOR"), "#111827"),
            pdf_accent_color=_parse_color(get("PDF_ACCENT_COLOR"), "#6366F1"),
            pdf_background_color=_parse_color(get("PDF_BACKGROUND_COLOR"), "#FFFFFF"),
            pdf_photos_per_page=_parse_int(
                get("PDF_PHOTOS_PER_PAGE"),
                4,
                name="PDF_PHOTOS_PER_PAGE",
                min_value=1,
                max_value=12,
            ),
            pdf_show_page_number=_parse_bool(get("PDF_SHOW_PAGE_NUMBER"), True),
            pdf_show_branding=_parse_bool(get("PDF_SHOW_BRANDING"), True),
            pdf_show_generated_date=_parse_bool(get("PDF_SHOW_GENERATED_DATE"), True),
            pdf_show_watermark=_parse_bool(get("PDF_SHOW_WATERMARK"), False),
            pdf_include_images=_parse_bool(get("PDF_INCLUDE_IMAGES"), True),
            pdf_include_player_name=_parse_bool(get("PDF_INCLUDE_PLAYER_NAME"), True),
            pdf_include_difficulty=_parse_bool(get("PDF_INCLUDE_DIFFICULTY"), True),
            pdf_include_target_expression=_parse_bool(get("PDF_INCLUDE_TARGET_EXPRESSION"), True),
            pdf_include_detected_expression=_parse_bool(
                get("PDF_INCLUDE_DETECTED_EXPRESSION"), True
            ),
            pdf_include_match_score=_parse_bool(get("PDF_INCLUDE_MATCH_SCORE"), True),
            pdf_include_reaction_time=_parse_bool(get("PDF_INCLUDE_REACTION_TIME"), True),
            pdf_include_round_score=_parse_bool(get("PDF_INCLUDE_ROUND_SCORE"), True),
            pdf_include_total_score=_parse_bool(get("PDF_INCLUDE_TOTAL_SCORE"), True),
            pdf_include_success_rate=_parse_bool(get("PDF_INCLUDE_SUCCESS_RATE"), True),
            pdf_include_streak=_parse_bool(get("PDF_INCLUDE_STREAK"), True),
            pdf_include_result_status=_parse_bool(get("PDF_INCLUDE_RESULT_STATUS"), True),
            pdf_image_dpi=_parse_int(
                get("PDF_IMAGE_DPI"), 200, name="PDF_IMAGE_DPI", min_value=72, max_value=600
            ),
            pdf_image_quality=_parse_int(
                get("PDF_IMAGE_QUALITY"), 90, name="PDF_IMAGE_QUALITY", min_value=1, max_value=100
            ),
            pdf_max_image_width=_parse_int(
                get("PDF_MAX_IMAGE_WIDTH"),
                1600,
                name="PDF_MAX_IMAGE_WIDTH",
                min_value=64,
                max_value=4096,
            ),
            pdf_max_image_height=_parse_int(
                get("PDF_MAX_IMAGE_HEIGHT"),
                1600,
                name="PDF_MAX_IMAGE_HEIGHT",
                min_value=64,
                max_value=4096,
            ),
            pdf_image_fit=_parse_literal(
                get("PDF_IMAGE_FIT"),
                "contain",
                name="PDF_IMAGE_FIT",
                allowed=frozenset({"contain", "cover"}),
            ),
            pdf_image_background=_parse_color(get("PDF_IMAGE_BACKGROUND"), "#F3F4F6"),
            pdf_include_landmark_overlay=_parse_bool(get("PDF_INCLUDE_LANDMARK_OVERLAY"), False),
            pdf_reaction_layout=_parse_literal(
                get("PDF_REACTION_LAYOUT"),
                "best_moments",
                name="PDF_REACTION_LAYOUT",
                allowed=frozenset(
                    {"best_moments", "reaction_sequence", "full_contact_sheet"}
                ),
            ),
            pdf_preview_default_zoom=_parse_int(
                get("PDF_PREVIEW_DEFAULT_ZOOM"),
                100,
                name="PDF_PREVIEW_DEFAULT_ZOOM",
                min_value=25,
                max_value=400,
            ),
            pdf_preview_min_zoom=_parse_int(
                get("PDF_PREVIEW_MIN_ZOOM"),
                50,
                name="PDF_PREVIEW_MIN_ZOOM",
                min_value=25,
                max_value=400,
            ),
            pdf_preview_max_zoom=_parse_int(
                get("PDF_PREVIEW_MAX_ZOOM"),
                200,
                name="PDF_PREVIEW_MAX_ZOOM",
                min_value=25,
                max_value=400,
            ),
            pdf_enable_page_navigation=_parse_bool(get("PDF_ENABLE_PAGE_NAVIGATION"), True),
            pdf_allow_report_without_images=_parse_bool(
                get("PDF_ALLOW_REPORT_WITHOUT_IMAGES"), True
            ),
            pdf_include_face_images_without_consent=_parse_bool(
                get("PDF_INCLUDE_FACE_IMAGES_WITHOUT_CONSENT"), False
            ),
            enable_report_upload=_parse_bool(get("ENABLE_REPORT_UPLOAD"), False),
            delete_temp_reports=_parse_bool(get("DELETE_TEMP_REPORTS"), True),
            report_retention_days=_parse_int(
                get("REPORT_RETENTION_DAYS"),
                7,
                name="REPORT_RETENTION_DAYS",
                min_value=0,
                max_value=3650,
            ),
            enable_automatic_report_cleanup=_parse_bool(
                get("ENABLE_AUTOMATIC_REPORT_CLEANUP"), True
            ),
            keep_exported_reports=_parse_bool(get("KEEP_EXPORTED_REPORTS"), True),
            enable_leaderboard=_parse_bool(get("ENABLE_LEADERBOARD"), False),
            enable_multiplayer_competition=_parse_bool(get("ENABLE_MULTIPLAYER_COMPETITION"), True),
            enable_online_multiplayer=_parse_bool(get("ENABLE_ONLINE_MULTIPLAYER"), False),
            multiplayer_mode=(get("MULTIPLAYER_MODE") or "local").lower(),
            multiplayer_camera_mode=(get("MULTIPLAYER_CAMERA_MODE") or "shared").lower(),
            multiplayer_min_players=_parse_int(
                get("MULTIPLAYER_MIN_PLAYERS"),
                2,
                name="MULTIPLAYER_MIN_PLAYERS",
                min_value=2,
                max_value=4,
            ),
            multiplayer_max_players=_parse_int(
                get("MULTIPLAYER_MAX_PLAYERS"),
                4,
                name="MULTIPLAYER_MAX_PLAYERS",
                min_value=2,
                max_value=4,
            ),
            multiplayer_default_players=_parse_int(
                get("MULTIPLAYER_DEFAULT_PLAYERS"),
                2,
                name="MULTIPLAYER_DEFAULT_PLAYERS",
                min_value=2,
                max_value=4,
            ),
            single_player_max_faces=_parse_int(
                get("SINGLE_PLAYER_MAX_FACES"),
                1,
                name="SINGLE_PLAYER_MAX_FACES",
                min_value=1,
                max_value=4,
            ),
            multiplayer_max_faces=_parse_int(
                get("MULTIPLAYER_MAX_FACES"),
                4,
                name="MULTIPLAYER_MAX_FACES",
                min_value=1,
                max_value=4,
            ),
            multiplayer_detection_confidence=_parse_float(
                get("MULTIPLAYER_DETECTION_CONFIDENCE"),
                0.70,
                name="MULTIPLAYER_DETECTION_CONFIDENCE",
                min_value=0.0,
                max_value=1.0,
            ),
            multiplayer_face_presence_confidence=_parse_float(
                get("MULTIPLAYER_FACE_PRESENCE_CONFIDENCE"),
                0.70,
                name="MULTIPLAYER_FACE_PRESENCE_CONFIDENCE",
                min_value=0.0,
                max_value=1.0,
            ),
            multiplayer_tracking_confidence=_parse_float(
                get("MULTIPLAYER_TRACKING_CONFIDENCE"),
                0.70,
                name="MULTIPLAYER_TRACKING_CONFIDENCE",
                min_value=0.0,
                max_value=1.0,
            ),
            multiplayer_ai_target_fps=_parse_int(
                get("MULTIPLAYER_AI_TARGET_FPS"),
                24,
                name="MULTIPLAYER_AI_TARGET_FPS",
                min_value=1,
                max_value=60,
            ),
            enable_multi_face_tracking=_parse_bool(get("ENABLE_MULTI_FACE_TRACKING"), True),
            tracking_method=(get("TRACKING_METHOD") or "spatial").lower(),
            tracking_max_missed_frames=_parse_int(
                get("TRACKING_MAX_MISSED_FRAMES"),
                15,
                name="TRACKING_MAX_MISSED_FRAMES",
                min_value=1,
                max_value=120,
            ),
            tracking_lost_timeout_ms=_parse_int(
                get("TRACKING_LOST_TIMEOUT_MS"),
                1000,
                name="TRACKING_LOST_TIMEOUT_MS",
                min_value=100,
                max_value=30_000,
            ),
            tracking_reacquire_timeout_ms=_parse_int(
                get("TRACKING_REACQUIRE_TIMEOUT_MS"),
                3000,
                name="TRACKING_REACQUIRE_TIMEOUT_MS",
                min_value=100,
                max_value=60_000,
            ),
            tracking_min_stable_frames=_parse_int(
                get("TRACKING_MIN_STABLE_FRAMES"),
                5,
                name="TRACKING_MIN_STABLE_FRAMES",
                min_value=1,
                max_value=60,
            ),
            tracking_iou_threshold=_parse_float(
                get("TRACKING_IOU_THRESHOLD"),
                0.25,
                name="TRACKING_IOU_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            tracking_max_center_distance=_parse_float(
                get("TRACKING_MAX_CENTER_DISTANCE"),
                0.15,
                name="TRACKING_MAX_CENTER_DISTANCE",
                min_value=0.0,
                max_value=1.0,
            ),
            tracking_iou_weight=_parse_float(
                get("TRACKING_IOU_WEIGHT"),
                0.60,
                name="TRACKING_IOU_WEIGHT",
                min_value=0.0,
                max_value=1.0,
            ),
            tracking_distance_weight=_parse_float(
                get("TRACKING_DISTANCE_WEIGHT"),
                0.40,
                name="TRACKING_DISTANCE_WEIGHT",
                min_value=0.0,
                max_value=1.0,
            ),
            tracking_ambiguity_margin=_parse_float(
                get("TRACKING_AMBIGUITY_MARGIN"),
                0.10,
                name="TRACKING_AMBIGUITY_MARGIN",
                min_value=0.0,
                max_value=1.0,
            ),
            player_assignment_mode=(get("PLAYER_ASSIGNMENT_MODE") or "left_to_right").lower(),
            enable_manual_player_assignment=_parse_bool(
                get("ENABLE_MANUAL_PLAYER_ASSIGNMENT"), True
            ),
            enable_automatic_player_assignment=_parse_bool(
                get("ENABLE_AUTOMATIC_PLAYER_ASSIGNMENT"), True
            ),
            lock_player_assignment=_parse_bool(get("LOCK_PLAYER_ASSIGNMENT"), True),
            allow_player_reassignment=_parse_bool(get("ALLOW_PLAYER_REASSIGNMENT"), True),
            allow_ambiguous_auto_reassignment=_parse_bool(
                get("ALLOW_AMBIGUOUS_AUTO_REASSIGNMENT"), False
            ),
            require_unique_player_names=_parse_bool(get("REQUIRE_UNIQUE_PLAYER_NAMES"), True),
            require_all_players_visible=_parse_bool(get("REQUIRE_ALL_PLAYERS_VISIBLE"), True),
            player_ready_hold_ms=_parse_int(
                get("PLAYER_READY_HOLD_MS"),
                1500,
                name="PLAYER_READY_HOLD_MS",
                min_value=0,
                max_value=10_000,
            ),
            player_ready_min_face_size=_parse_float(
                get("PLAYER_READY_MIN_FACE_SIZE"),
                0.08,
                name="PLAYER_READY_MIN_FACE_SIZE",
                min_value=0.0,
                max_value=1.0,
            ),
            player_ready_max_face_overlap=_parse_float(
                get("PLAYER_READY_MAX_FACE_OVERLAP"),
                0.15,
                name="PLAYER_READY_MAX_FACE_OVERLAP",
                min_value=0.0,
                max_value=1.0,
            ),
            player_ready_require_neutral=_parse_bool(get("PLAYER_READY_REQUIRE_NEUTRAL"), False),
            multiplayer_match_threshold=_parse_float(
                get("MULTIPLAYER_MATCH_THRESHOLD"),
                0.80,
                name="MULTIPLAYER_MATCH_THRESHOLD",
                min_value=0.0,
                max_value=1.0,
            ),
            multiplayer_expression_hold_ms=_parse_int(
                get("MULTIPLAYER_EXPRESSION_HOLD_MS"),
                500,
                name="MULTIPLAYER_EXPRESSION_HOLD_MS",
                min_value=0,
                max_value=5000,
            ),
            multiplayer_smoothing_window=_parse_int(
                get("MULTIPLAYER_SMOOTHING_WINDOW"),
                5,
                name="MULTIPLAYER_SMOOTHING_WINDOW",
                min_value=1,
                max_value=30,
            ),
            reset_validation_on_track_lost=_parse_bool(get("RESET_VALIDATION_ON_TRACK_LOST"), True),
            reset_validation_on_reassignment=_parse_bool(
                get("RESET_VALIDATION_ON_REASSIGNMENT"), True
            ),
            multiplayer_camera_width=_parse_int(
                get("MULTIPLAYER_CAMERA_WIDTH"),
                1280,
                name="MULTIPLAYER_CAMERA_WIDTH",
                min_value=160,
                max_value=7680,
            ),
            multiplayer_camera_height=_parse_int(
                get("MULTIPLAYER_CAMERA_HEIGHT"),
                720,
                name="MULTIPLAYER_CAMERA_HEIGHT",
                min_value=120,
                max_value=4320,
            ),
            multiplayer_camera_fps=_parse_int(
                get("MULTIPLAYER_CAMERA_FPS"),
                30,
                name="MULTIPLAYER_CAMERA_FPS",
                min_value=1,
                max_value=120,
            ),
            multiplayer_camera_mirror=_parse_bool(get("MULTIPLAYER_CAMERA_MIRROR"), True),
            player_1_color=_parse_color(get("PLAYER_1_COLOR"), "#6366F1"),
            player_2_color=_parse_color(get("PLAYER_2_COLOR"), "#10B981"),
            player_3_color=_parse_color(get("PLAYER_3_COLOR"), "#F59E0B"),
            player_4_color=_parse_color(get("PLAYER_4_COLOR"), "#EC4899"),
            enable_multiplayer_capture_test=_parse_bool(
                get("ENABLE_MULTIPLAYER_CAPTURE_TEST"), True
            ),
            require_individual_capture_consent=_parse_bool(
                get("REQUIRE_INDIVIDUAL_CAPTURE_CONSENT"), True
            ),
            multiplayer_capture_dir=_resolve_path(
                get("MULTIPLAYER_CAPTURE_DIR") or "storage/captures/multiplayer", root
            ),
            multiplayer_capture_face_padding=_parse_float(
                get("MULTIPLAYER_CAPTURE_FACE_PADDING"),
                0.20,
                name="MULTIPLAYER_CAPTURE_FACE_PADDING",
                min_value=0.0,
                max_value=1.0,
            ),
            multiplayer_capture_quality=_parse_int(
                get("MULTIPLAYER_CAPTURE_QUALITY"),
                95,
                name="MULTIPLAYER_CAPTURE_QUALITY",
                min_value=1,
                max_value=100,
            ),
            capture_multiple_faces_in_single_image=_parse_bool(
                get("CAPTURE_MULTIPLE_FACES_IN_SINGLE_IMAGE"), False
            ),
            show_player_bounding_boxes=_parse_bool(get("SHOW_PLAYER_BOUNDING_BOXES"), True),
            show_player_names=_parse_bool(get("SHOW_PLAYER_NAMES"), True),
            show_player_track_ids=_parse_bool(get("SHOW_PLAYER_TRACK_IDS"), False),
            show_player_landmarks=_parse_bool(get("SHOW_PLAYER_LANDMARKS"), True),
            show_individual_match_scores=_parse_bool(get("SHOW_INDIVIDUAL_MATCH_SCORES"), True),
            show_player_tracking_status=_parse_bool(get("SHOW_PLAYER_TRACKING_STATUS"), True),
            show_player_ready_status=_parse_bool(get("SHOW_PLAYER_READY_STATUS"), True),
            show_multiplayer_debug_panel=_parse_bool(get("SHOW_MULTIPLAYER_DEBUG_PANEL"), True),
            enable_multiplayer_scoring=_parse_bool(get("ENABLE_MULTIPLAYER_SCORING"), True),
            enable_multiplayer_leaderboard=_parse_bool(get("ENABLE_MULTIPLAYER_LEADERBOARD"), True),
            enable_multiplayer_pdf_export=(
                enable_mp_pdf := _parse_bool(get("ENABLE_MULTIPLAYER_PDF_EXPORT"), True)
            ),
            multiplayer_default_game_mode=_parse_literal(
                get("MULTIPLAYER_DEFAULT_GAME_MODE"),
                "reaction_race",
                name="MULTIPLAYER_DEFAULT_GAME_MODE",
                allowed=frozenset({"reaction_race", "reaction_survival"}),
            ),
            enable_reaction_race=_parse_bool(get("ENABLE_REACTION_RACE"), True),
            enable_reaction_survival=_parse_bool(get("ENABLE_REACTION_SURVIVAL"), True),
            require_all_players_ready=_parse_bool(get("REQUIRE_ALL_PLAYERS_READY"), True),
            multiplayer_difficulty=_parse_literal(
                get("MULTIPLAYER_DIFFICULTY"),
                "normal",
                name="MULTIPLAYER_DIFFICULTY",
                allowed=frozenset({"easy", "normal", "hard"}),
            ),
            multiplayer_total_rounds=_parse_int(
                get("MULTIPLAYER_TOTAL_ROUNDS"),
                8,
                name="MULTIPLAYER_TOTAL_ROUNDS",
                min_value=1,
                max_value=100,
            ),
            multiplayer_round_duration_seconds=_parse_float(
                get("MULTIPLAYER_ROUND_DURATION_SECONDS"),
                5.0,
                name="MULTIPLAYER_ROUND_DURATION_SECONDS",
                min_value=1.0,
                max_value=120.0,
            ),
            multiplayer_countdown_seconds=_parse_int(
                get("MULTIPLAYER_COUNTDOWN_SECONDS"),
                3,
                name="MULTIPLAYER_COUNTDOWN_SECONDS",
                min_value=0,
                max_value=30,
            ),
            multiplayer_round_transition_ms=_parse_int(
                get("MULTIPLAYER_ROUND_TRANSITION_MS"),
                2000,
                name="MULTIPLAYER_ROUND_TRANSITION_MS",
                min_value=0,
                max_value=30_000,
            ),
            multiplayer_shared_challenges=_parse_bool(get("MULTIPLAYER_SHARED_CHALLENGES"), True),
            multiplayer_balanced_challenges=_parse_bool(
                get("MULTIPLAYER_BALANCED_CHALLENGES"), True
            ),
            multiplayer_allow_consecutive_duplicates=_parse_bool(
                get("MULTIPLAYER_ALLOW_CONSECUTIVE_DUPLICATES"), False
            ),
            multiplayer_require_neutral_reset=_parse_bool(
                get("MULTIPLAYER_REQUIRE_NEUTRAL_RESET"), True
            ),
            multiplayer_neutral_hold_ms=_parse_int(
                get("MULTIPLAYER_NEUTRAL_HOLD_MS"),
                200,
                name="MULTIPLAYER_NEUTRAL_HOLD_MS",
                min_value=0,
                max_value=10_000,
            ),
            multiplayer_max_tracking_gap_ms=_parse_int(
                get("MULTIPLAYER_MAX_TRACKING_GAP_MS"),
                250,
                name="MULTIPLAYER_MAX_TRACKING_GAP_MS",
                min_value=0,
                max_value=10_000,
            ),
            multiplayer_correct_score=_parse_int(
                get("MULTIPLAYER_CORRECT_SCORE"),
                100,
                name="MULTIPLAYER_CORRECT_SCORE",
                min_value=0,
                max_value=10_000,
            ),
            multiplayer_incorrect_score=_parse_int(
                get("MULTIPLAYER_INCORRECT_SCORE"),
                0,
                name="MULTIPLAYER_INCORRECT_SCORE",
                min_value=0,
                max_value=10_000,
            ),
            multiplayer_timeout_score=_parse_int(
                get("MULTIPLAYER_TIMEOUT_SCORE"),
                0,
                name="MULTIPLAYER_TIMEOUT_SCORE",
                min_value=0,
                max_value=10_000,
            ),
            multiplayer_enable_speed_bonus=_parse_bool(get("MULTIPLAYER_ENABLE_SPEED_BONUS"), True),
            multiplayer_max_speed_bonus=_parse_int(
                get("MULTIPLAYER_MAX_SPEED_BONUS"),
                50,
                name="MULTIPLAYER_MAX_SPEED_BONUS",
                min_value=0,
                max_value=10_000,
            ),
            multiplayer_enable_streak_bonus=_parse_bool(
                get("MULTIPLAYER_ENABLE_STREAK_BONUS"), True
            ),
            multiplayer_streak_interval=_parse_int(
                get("MULTIPLAYER_STREAK_INTERVAL"),
                3,
                name="MULTIPLAYER_STREAK_INTERVAL",
                min_value=1,
                max_value=100,
            ),
            multiplayer_streak_bonus_points=_parse_int(
                get("MULTIPLAYER_STREAK_BONUS_POINTS"),
                25,
                name="MULTIPLAYER_STREAK_BONUS_POINTS",
                min_value=0,
                max_value=10_000,
            ),
            multiplayer_enable_first_reaction_bonus=_parse_bool(
                get("MULTIPLAYER_ENABLE_FIRST_REACTION_BONUS"), False
            ),
            multiplayer_first_reaction_bonus=_parse_int(
                get("MULTIPLAYER_FIRST_REACTION_BONUS"),
                20,
                name="MULTIPLAYER_FIRST_REACTION_BONUS",
                min_value=0,
                max_value=10_000,
            ),
            survival_starting_lives=_parse_int(
                get("SURVIVAL_STARTING_LIVES"),
                3,
                name="SURVIVAL_STARTING_LIVES",
                min_value=1,
                max_value=10,
            ),
            survival_max_rounds=_parse_int(
                get("SURVIVAL_MAX_ROUNDS"),
                20,
                name="SURVIVAL_MAX_ROUNDS",
                min_value=1,
                max_value=100,
            ),
            survival_min_round_duration_seconds=_parse_float(
                get("SURVIVAL_MIN_ROUND_DURATION_SECONDS"),
                2.0,
                name="SURVIVAL_MIN_ROUND_DURATION_SECONDS",
                min_value=0.5,
                max_value=120.0,
            ),
            survival_enable_progressive_difficulty=_parse_bool(
                get("SURVIVAL_ENABLE_PROGRESSIVE_DIFFICULTY"), True
            ),
            survival_difficulty_interval=_parse_int(
                get("SURVIVAL_DIFFICULTY_INTERVAL"),
                4,
                name="SURVIVAL_DIFFICULTY_INTERVAL",
                min_value=1,
                max_value=100,
            ),
            survival_time_reduction_seconds=_parse_float(
                get("SURVIVAL_TIME_REDUCTION_SECONDS"),
                0.5,
                name="SURVIVAL_TIME_REDUCTION_SECONDS",
                min_value=0.0,
                max_value=30.0,
            ),
            survival_allow_eliminated_player_return=_parse_bool(
                get("SURVIVAL_ALLOW_ELIMINATED_PLAYER_RETURN"), False
            ),
            multiplayer_ranking_primary=_parse_literal(
                get("MULTIPLAYER_RANKING_PRIMARY"),
                "total_score",
                name="MULTIPLAYER_RANKING_PRIMARY",
                allowed=_ranking_metric_allowed,
            ),
            multiplayer_ranking_secondary=_parse_literal(
                get("MULTIPLAYER_RANKING_SECONDARY"),
                "correct_reactions",
                name="MULTIPLAYER_RANKING_SECONDARY",
                allowed=_ranking_metric_allowed,
            ),
            multiplayer_ranking_tertiary=_parse_literal(
                get("MULTIPLAYER_RANKING_TERTIARY"),
                "average_reaction_time",
                name="MULTIPLAYER_RANKING_TERTIARY",
                allowed=_ranking_metric_allowed,
            ),
            multiplayer_allow_tied_winners=_parse_bool(get("MULTIPLAYER_ALLOW_TIED_WINNERS"), True),
            multiplayer_reaction_tie_tolerance_ms=_parse_int(
                get("MULTIPLAYER_REACTION_TIE_TOLERANCE_MS"),
                50,
                name="MULTIPLAYER_REACTION_TIE_TOLERANCE_MS",
                min_value=0,
                max_value=5000,
            ),
            multiplayer_pause_on_camera_error=_parse_bool(
                get("MULTIPLAYER_PAUSE_ON_CAMERA_ERROR"), True
            ),
            multiplayer_pause_on_tracking_ambiguity=_parse_bool(
                get("MULTIPLAYER_PAUSE_ON_TRACKING_AMBIGUITY"), True
            ),
            multiplayer_tracking_grace_period_ms=_parse_int(
                get("MULTIPLAYER_TRACKING_GRACE_PERIOD_MS"),
                1000,
                name="MULTIPLAYER_TRACKING_GRACE_PERIOD_MS",
                min_value=0,
                max_value=30_000,
            ),
            multiplayer_max_recovery_seconds=_parse_int(
                get("MULTIPLAYER_MAX_RECOVERY_SECONDS"),
                10,
                name="MULTIPLAYER_MAX_RECOVERY_SECONDS",
                min_value=0,
                max_value=300,
            ),
            multiplayer_max_automatic_pauses_per_round=_parse_int(
                get("MULTIPLAYER_MAX_AUTOMATIC_PAUSES_PER_ROUND"),
                2,
                name="MULTIPLAYER_MAX_AUTOMATIC_PAUSES_PER_ROUND",
                min_value=0,
                max_value=20,
            ),
            multiplayer_allow_manual_reassignment=_parse_bool(
                get("MULTIPLAYER_ALLOW_MANUAL_REASSIGNMENT"), True
            ),
            multiplayer_restart_invalidated_round=_parse_bool(
                get("MULTIPLAYER_RESTART_INVALIDATED_ROUND"), True
            ),
            multiplayer_enable_reaction_capture=_parse_bool(
                get("MULTIPLAYER_ENABLE_REACTION_CAPTURE"), True
            ),
            multiplayer_capture_correct_reactions=_parse_bool(
                get("MULTIPLAYER_CAPTURE_CORRECT_REACTIONS"), True
            ),
            multiplayer_capture_failed_reactions=_parse_bool(
                get("MULTIPLAYER_CAPTURE_FAILED_REACTIONS"), True
            ),
            multiplayer_capture_timeout_reactions=_parse_bool(
                get("MULTIPLAYER_CAPTURE_TIMEOUT_REACTIONS"), True
            ),
            multiplayer_pdf_enabled=_parse_bool(get("MULTIPLAYER_PDF_ENABLED"), enable_mp_pdf),
            multiplayer_pdf_after_each_round=_parse_bool(
                get("MULTIPLAYER_PDF_AFTER_EACH_ROUND"), True
            ),
            multiplayer_pdf_after_game=_parse_bool(get("MULTIPLAYER_PDF_AFTER_GAME"), True),
            multiplayer_pdf_individual_reports=_parse_bool(
                get("MULTIPLAYER_PDF_INDIVIDUAL_REPORTS"), True
            ),
            multiplayer_pdf_group_report=_parse_bool(get("MULTIPLAYER_PDF_GROUP_REPORT"), True),
            multiplayer_pdf_winner_summary=_parse_bool(get("MULTIPLAYER_PDF_WINNER_SUMMARY"), True),
            multiplayer_pdf_page_size=_parse_literal(
                get("MULTIPLAYER_PDF_PAGE_SIZE"),
                "a4",
                name="MULTIPLAYER_PDF_PAGE_SIZE",
                allowed=frozenset({"a4"}),
            ),
            multiplayer_pdf_orientation=_parse_literal(
                get("MULTIPLAYER_PDF_ORIENTATION"),
                "portrait",
                name="MULTIPLAYER_PDF_ORIENTATION",
                allowed=frozenset({"portrait", "landscape"}),
            ),
            multiplayer_pdf_template=_parse_literal(
                get("MULTIPLAYER_PDF_TEMPLATE"),
                "photobooth",
                name="MULTIPLAYER_PDF_TEMPLATE",
                allowed=frozenset({"photobooth", "classic", "minimal"}),
            ),
            multiplayer_pdf_photos_per_page=_parse_int(
                get("MULTIPLAYER_PDF_PHOTOS_PER_PAGE"),
                4,
                name="MULTIPLAYER_PDF_PHOTOS_PER_PAGE",
                min_value=1,
                max_value=12,
            ),
            multiplayer_pdf_output_dir=_resolve_path(mp_pdf_output_dir_raw, root),
            multiplayer_pdf_include_rankings=_parse_bool(
                get("MULTIPLAYER_PDF_INCLUDE_RANKINGS"), True
            ),
            multiplayer_pdf_include_player_scores=_parse_bool(
                get("MULTIPLAYER_PDF_INCLUDE_PLAYER_SCORES"), True
            ),
            multiplayer_pdf_include_reaction_times=_parse_bool(
                get("MULTIPLAYER_PDF_INCLUDE_REACTION_TIMES"), True
            ),
            multiplayer_pdf_include_authorized_images=_parse_bool(
                get("MULTIPLAYER_PDF_INCLUDE_AUTHORIZED_IMAGES"), True
            ),
            enable_multiplayer_history=_parse_bool(get("ENABLE_MULTIPLAYER_HISTORY"), True),
            multiplayer_database_path=_resolve_path(mp_database_path_raw, root),
            multiplayer_session_dir=_resolve_path(mp_session_dir_raw, root),
            multiplayer_history_retention_days=_parse_int(
                get("MULTIPLAYER_HISTORY_RETENTION_DAYS"),
                30,
                name="MULTIPLAYER_HISTORY_RETENTION_DAYS",
                min_value=0,
                max_value=3650,
            ),
            show_live_multiplayer_rankings=_parse_bool(get("SHOW_LIVE_MULTIPLAYER_RANKINGS"), True),
            show_player_scores=_parse_bool(get("SHOW_PLAYER_SCORES"), True),
            show_player_streaks=_parse_bool(get("SHOW_PLAYER_STREAKS"), True),
            show_player_reaction_status=_parse_bool(get("SHOW_PLAYER_REACTION_STATUS"), True),
            show_player_reaction_time=_parse_bool(get("SHOW_PLAYER_REACTION_TIME"), True),
            show_player_lives=_parse_bool(get("SHOW_PLAYER_LIVES"), True),
            show_winner_podium=_parse_bool(get("SHOW_WINNER_PODIUM"), True),
            show_round_results=_parse_bool(get("SHOW_ROUND_RESULTS"), True),
            enable_animations=enable_animations_val,
            enable_screen_transitions=_parse_bool(get("ENABLE_SCREEN_TRANSITIONS"), True),
            enable_countdown_animation=_parse_bool(get("ENABLE_COUNTDOWN_ANIMATION"), True),
            enable_score_animation=_parse_bool(get("ENABLE_SCORE_ANIMATION"), True),
            enable_combo_animation=_parse_bool(get("ENABLE_COMBO_ANIMATION"), True),
            enable_confetti=_parse_bool(get("ENABLE_CONFETTI"), True),
            enable_celebration_effects=_parse_bool(get("ENABLE_CELEBRATION_EFFECTS"), True),
            enable_camera_feedback_effects=_parse_bool(
                get("ENABLE_CAMERA_FEEDBACK_EFFECTS"), True
            ),
            animation_duration_ms=_parse_int(
                get("ANIMATION_DURATION_MS"),
                250,
                name="ANIMATION_DURATION_MS",
                min_value=0,
                max_value=10_000,
            ),
            screen_transition_ms=_parse_int(
                get("SCREEN_TRANSITION_MS"),
                300,
                name="SCREEN_TRANSITION_MS",
                min_value=0,
                max_value=10_000,
            ),
            score_animation_ms=_parse_int(
                get("SCORE_ANIMATION_MS"),
                500,
                name="SCORE_ANIMATION_MS",
                min_value=0,
                max_value=10_000,
            ),
            countdown_animation_ms=_parse_int(
                get("COUNTDOWN_ANIMATION_MS"),
                800,
                name="COUNTDOWN_ANIMATION_MS",
                min_value=0,
                max_value=10_000,
            ),
            confetti_duration_ms=_parse_int(
                get("CONFETTI_DURATION_MS"),
                3000,
                name="CONFETTI_DURATION_MS",
                min_value=0,
                max_value=60_000,
            ),
            max_confetti_particles=_parse_int(
                get("MAX_CONFETTI_PARTICLES"),
                80,
                name="MAX_CONFETTI_PARTICLES",
                min_value=0,
                max_value=1000,
            ),
            animation_target_fps=_parse_int(
                get("ANIMATION_TARGET_FPS"),
                60,
                name="ANIMATION_TARGET_FPS",
                min_value=1,
                max_value=120,
            ),
            enable_sound_effects=_parse_bool(get("ENABLE_SOUND_EFFECTS"), True),
            enable_background_music=_parse_bool(get("ENABLE_BACKGROUND_MUSIC"), True),
            master_volume=_parse_float(
                get("MASTER_VOLUME"),
                0.70,
                name="MASTER_VOLUME",
                min_value=0.0,
                max_value=1.0,
            ),
            music_volume=_parse_float(
                get("MUSIC_VOLUME"),
                0.85,
                name="MUSIC_VOLUME",
                min_value=0.0,
                max_value=1.0,
            ),
            sfx_volume=_parse_float(
                get("SFX_VOLUME"),
                0.80,
                name="SFX_VOLUME",
                min_value=0.0,
                max_value=1.0,
            ),
            sound_asset_dir=_resolve_path(sound_asset_raw, root),
            music_asset_dir=_resolve_path(music_asset_raw, root),
            background_music_path=_resolve_path(background_music_raw, root),
            background_music_title=get("BACKGROUND_MUSIC_TITLE") or "Witch Doctor",
            music_start_on_game_begin=_parse_bool(get("MUSIC_START_ON_GAME_BEGIN"), True),
            music_stop_on_game_end=_parse_bool(get("MUSIC_STOP_ON_GAME_END"), True),
            music_loop=_parse_bool(get("MUSIC_LOOP"), True),
            music_start_offset_ms=_parse_int(
                get("MUSIC_START_OFFSET_MS"),
                0,
                name="MUSIC_START_OFFSET_MS",
                min_value=0,
                max_value=600_000,
            ),
            music_fade_in_on_start=_parse_bool(get("MUSIC_FADE_IN_ON_START"), False),
            music_fade_out_on_stop=_parse_bool(get("MUSIC_FADE_OUT_ON_STOP"), False),
            music_fade_in_ms=_parse_int(
                get("MUSIC_FADE_IN_MS"), 500, name="MUSIC_FADE_IN_MS", min_value=0, max_value=30_000
            ),
            music_fade_out_ms=_parse_int(
                get("MUSIC_FADE_OUT_MS"),
                500,
                name="MUSIC_FADE_OUT_MS",
                min_value=0,
                max_value=30_000,
            ),
            enable_rhythm_mode=_parse_bool(get("ENABLE_RHYTHM_MODE"), False),
            rhythm_mode_default=_parse_bool(get("RHYTHM_MODE_DEFAULT"), False),
            music_bpm=_parse_float(
                get("MUSIC_BPM"), 0.0, name="MUSIC_BPM", min_value=0.0, max_value=400.0
            ),
            beat_offset_ms=_parse_int(
                get("BEAT_OFFSET_MS"), 0, name="BEAT_OFFSET_MS", min_value=0, max_value=60_000
            ),
            easy_beats_per_challenge=_parse_int(
                get("EASY_BEATS_PER_CHALLENGE"),
                8,
                name="EASY_BEATS_PER_CHALLENGE",
                min_value=1,
                max_value=64,
            ),
            normal_beats_per_challenge=_parse_int(
                get("NORMAL_BEATS_PER_CHALLENGE"),
                4,
                name="NORMAL_BEATS_PER_CHALLENGE",
                min_value=1,
                max_value=64,
            ),
            hard_beats_per_challenge=_parse_int(
                get("HARD_BEATS_PER_CHALLENGE"),
                2,
                name="HARD_BEATS_PER_CHALLENGE",
                min_value=1,
                max_value=64,
            ),
            enable_camera_border_feedback=_parse_bool(
                get("ENABLE_CAMERA_BORDER_FEEDBACK"), True
            ),
            show_expression_hold_progress=_parse_bool(
                get("SHOW_EXPRESSION_HOLD_PROGRESS"), True
            ),
            show_animated_scores=_parse_bool(get("SHOW_ANIMATED_SCORES"), True),
            show_combo_indicator=_parse_bool(get("SHOW_COMBO_INDICATOR"), True),
            show_speed_bonus=_parse_bool(get("SHOW_SPEED_BONUS"), True),
            show_streak_bonus=_parse_bool(get("SHOW_STREAK_BONUS"), True),
            show_reaction_capture_flash=_parse_bool(get("SHOW_REACTION_CAPTURE_FLASH"), True),
            show_dynamic_leaderboard=_parse_bool(get("SHOW_DYNAMIC_LEADERBOARD"), True),
            show_player_avatars=_parse_bool(get("SHOW_PLAYER_AVATARS"), True),
            show_player_color_identifiers=_parse_bool(
                get("SHOW_PLAYER_COLOR_IDENTIFIERS"), True
            ),
            show_winner_celebration=_parse_bool(get("SHOW_WINNER_CELEBRATION"), True),
            enable_keyboard_navigation=_parse_bool(get("ENABLE_KEYBOARD_NAVIGATION"), True),
            enable_reduced_motion=_parse_bool(get("ENABLE_REDUCED_MOTION"), False),
            enable_high_contrast_mode=_parse_bool(get("ENABLE_HIGH_CONTRAST_MODE"), False),
            enable_colorblind_friendly_mode=_parse_bool(
                get("ENABLE_COLORBLIND_FRIENDLY_MODE"), False
            ),
            enable_visual_sound_indicators=_parse_bool(
                get("ENABLE_VISUAL_SOUND_INDICATORS"), True
            ),
            enable_flash_effects=_parse_bool(get("ENABLE_FLASH_EFFECTS"), False),
            enable_accessibility_labels=_parse_bool(get("ENABLE_ACCESSIBILITY_LABELS"), True),
            enable_onboarding=_parse_bool(get("ENABLE_ONBOARDING"), True),
            show_first_launch_tutorial=_parse_bool(get("SHOW_FIRST_LAUNCH_TUTORIAL"), True),
            enable_how_to_play=_parse_bool(get("ENABLE_HOW_TO_PLAY"), True),
            enable_enhanced_pdf_preview=_parse_bool(get("ENABLE_ENHANCED_PDF_PREVIEW"), True),
            enable_report_template_selector=_parse_bool(
                get("ENABLE_REPORT_TEMPLATE_SELECTOR"), True
            ),
            enable_report_thumbnails=_parse_bool(get("ENABLE_REPORT_THUMBNAILS"), True),
            enable_quick_pdf_export=_parse_bool(get("ENABLE_QUICK_PDF_EXPORT"), True),
            save_user_preferences=_parse_bool(get("SAVE_USER_PREFERENCES"), True),
            preferences_path=_resolve_path(preferences_path_raw, root),
            enable_advanced_animations=_parse_bool(
                get("ENABLE_ADVANCED_ANIMATIONS"), enable_animations_val
            ),
            enable_cloud_sync=_parse_bool(get("ENABLE_CLOUD_SYNC"), False),
            storage_mode=_parse_literal(
                get("STORAGE_MODE"),
                "project",
                name="STORAGE_MODE",
                allowed=_storage_mode_allowed,
            ),
            enable_adaptive_ai_fps=_parse_bool(get("ENABLE_ADAPTIVE_AI_FPS"), False),
            ai_min_processing_fps=_parse_int(
                get("AI_MIN_PROCESSING_FPS"),
                12,
                name="AI_MIN_PROCESSING_FPS",
                min_value=1,
                max_value=60,
            ),
            ai_max_processing_fps=_parse_int(
                get("AI_MAX_PROCESSING_FPS"),
                30,
                name="AI_MAX_PROCESSING_FPS",
                min_value=1,
                max_value=120,
            ),
            ai_max_result_age_ms=_parse_int(
                get("AI_MAX_RESULT_AGE_MS"),
                150,
                name="AI_MAX_RESULT_AGE_MS",
                min_value=0,
                max_value=10_000,
            ),
            ai_drop_stale_frames=_parse_bool(get("AI_DROP_STALE_FRAMES"), True),
            enable_expression_calibration=_parse_bool(
                get("ENABLE_EXPRESSION_CALIBRATION"), False
            ),
            enable_expression_hysteresis=_parse_bool(
                get("ENABLE_EXPRESSION_HYSTERESIS"), False
            ),
            expression_hysteresis_exit_delta=_parse_float(
                get("EXPRESSION_HYSTERESIS_EXIT_DELTA"),
                0.05,
                name="EXPRESSION_HYSTERESIS_EXIT_DELTA",
                min_value=0.0,
                max_value=1.0,
            ),
            enable_session_recovery=_parse_bool(get("ENABLE_SESSION_RECOVERY"), False),
            enable_atomic_session_writes=_parse_bool(
                get("ENABLE_ATOMIC_SESSION_WRITES"), True
            ),
            enable_database_integrity_check=_parse_bool(
                get("ENABLE_DATABASE_INTEGRITY_CHECK"), True
            ),
            enable_local_crash_reports=_parse_bool(
                get("ENABLE_LOCAL_CRASH_REPORTS"), False
            ),
            enable_health_check=_parse_bool(get("ENABLE_HEALTH_CHECK"), False),
            enable_performance_monitor=_parse_bool(get("ENABLE_PERFORMANCE_MONITOR"), False),
        )

        from src.core.resource_manager import apply_user_storage_to_settings

        return apply_user_storage_to_settings(instance)


def get_settings(env_file: Path | None = None) -> Settings:
    """Load settings from the project `.env` file."""
    return Settings.load(env_file=env_file)
