"""Multiplayer runtime configuration derived from application settings."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config.settings import Settings
from src.core.enums import ExpressionLabel


@dataclass(frozen=True)
class MultiplayerConfig:
    """Subset of settings used by multiplayer detection and lobby flows."""

    min_players: int
    max_players: int
    default_players: int
    max_faces: int
    camera_mirror: bool
    match_threshold: float
    expression_hold_ms: int
    smoothing_window: int
    reset_validation_on_track_lost: bool
    reset_validation_on_reassignment: bool
    enable_automatic_player_assignment: bool
    enable_manual_player_assignment: bool
    lock_player_assignment: bool
    allow_player_reassignment: bool
    player_ready_hold_ms: int
    player_ready_min_face_size: float
    player_ready_max_face_overlap: float
    player_ready_require_neutral: bool
    tracking_min_stable_frames: int
    require_all_players_visible: bool
    require_individual_capture_consent: bool
    multiplayer_capture_dir: Path
    capture_face_padding: float
    capture_quality: int
    enable_reaction_capture: bool
    capture_correct_reactions: bool
    capture_failed_reactions: bool
    capture_timeout_reactions: bool
    player_colors: tuple[str, ...]
    enabled_expressions: tuple[ExpressionLabel, ...]
    smile_threshold: float
    sad_threshold: float
    scream_threshold: float
    angry_threshold: float
    pause_on_camera_error: bool = True
    pause_on_tracking_ambiguity: bool = True
    enable_expression_hysteresis: bool = False
    expression_hysteresis_exit_delta: float = 0.05

    @classmethod
    def from_settings(cls, settings: Settings) -> MultiplayerConfig:
        colors = (
            settings.player_1_color,
            settings.player_2_color,
            settings.player_3_color,
            settings.player_4_color,
        )
        return cls(
            min_players=settings.multiplayer_min_players,
            max_players=settings.multiplayer_max_players,
            default_players=settings.multiplayer_default_players,
            max_faces=settings.multiplayer_max_faces,
            camera_mirror=settings.multiplayer_camera_mirror,
            match_threshold=settings.multiplayer_match_threshold,
            expression_hold_ms=settings.multiplayer_expression_hold_ms,
            smoothing_window=settings.multiplayer_smoothing_window,
            reset_validation_on_track_lost=settings.reset_validation_on_track_lost,
            reset_validation_on_reassignment=settings.reset_validation_on_reassignment,
            enable_automatic_player_assignment=settings.enable_automatic_player_assignment,
            enable_manual_player_assignment=settings.enable_manual_player_assignment,
            lock_player_assignment=settings.lock_player_assignment,
            allow_player_reassignment=settings.allow_player_reassignment,
            player_ready_hold_ms=settings.player_ready_hold_ms,
            player_ready_min_face_size=settings.player_ready_min_face_size,
            player_ready_max_face_overlap=settings.player_ready_max_face_overlap,
            player_ready_require_neutral=settings.player_ready_require_neutral,
            tracking_min_stable_frames=settings.tracking_min_stable_frames,
            require_all_players_visible=settings.require_all_players_visible,
            require_individual_capture_consent=settings.require_individual_capture_consent,
            multiplayer_capture_dir=settings.multiplayer_capture_dir,
            capture_face_padding=settings.multiplayer_capture_face_padding,
            capture_quality=settings.multiplayer_capture_quality,
            enable_reaction_capture=settings.multiplayer_enable_reaction_capture,
            capture_correct_reactions=settings.multiplayer_capture_correct_reactions,
            capture_failed_reactions=settings.multiplayer_capture_failed_reactions,
            capture_timeout_reactions=settings.multiplayer_capture_timeout_reactions,
            player_colors=colors,
            enabled_expressions=settings.enabled_expressions,
            smile_threshold=settings.smile_threshold,
            sad_threshold=settings.sad_threshold,
            scream_threshold=settings.scream_threshold,
            angry_threshold=settings.angry_threshold,
            pause_on_camera_error=settings.multiplayer_pause_on_camera_error,
            pause_on_tracking_ambiguity=settings.multiplayer_pause_on_tracking_ambiguity,
            enable_expression_hysteresis=settings.enable_expression_hysteresis,
            expression_hysteresis_exit_delta=settings.expression_hysteresis_exit_delta,
        )
