"""Aggregated multi-player frame result."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from src.multiplayer.player_detection_result import PlayerDetectionResult


@dataclass(frozen=True)
class MultiplayerDetectionResult:
    """One multiplayer inference frame with per-slot results."""

    session_id: UUID
    frame_id: int
    timestamp: float
    registered_player_count: int
    detected_face_count: int
    assigned_player_count: int
    ready_player_count: int
    all_players_ready: bool
    tracking_warning: str | None = None
    inference_time_ms: float = 0.0
    processing_fps: float = 0.0
    player_results: tuple[PlayerDetectionResult, ...] = field(default_factory=tuple)

    def belongs_to_session(self, session_id: UUID) -> bool:
        return self.session_id == session_id
