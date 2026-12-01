"""Phase 4 multiplayer UI helpers and config."""

from __future__ import annotations

from uuid import uuid4

import numpy as np
import pytest

from config.settings import Settings
from src.core.enums import ExpressionLabel, TrackingState, ValidationStatus
from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult
from src.multiplayer.player_detection_result import PlayerDetectionResult
from src.ui.components.multi_face_overlay import draw_multiplayer_overlays


def test_multiplayer_config_from_settings() -> None:
    settings = Settings()
    config = MultiplayerConfig.from_settings(settings)
    assert config.min_players == settings.multiplayer_min_players
    assert config.max_players == settings.multiplayer_max_players
    assert config.max_faces == settings.multiplayer_max_faces
    assert len(config.player_colors) == 4
    assert config.pause_on_camera_error == settings.multiplayer_pause_on_camera_error
    assert config.pause_on_tracking_ambiguity == settings.multiplayer_pause_on_tracking_ambiguity


def test_draw_multiplayer_overlays_blank_frame() -> None:
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    sid = uuid4()
    pid = uuid4()
    pr = PlayerDetectionResult(
        session_id=sid,
        player_id=pid,
        player_name="A",
        slot_number=1,
        track_id=uuid4(),
        frame_id=1,
        timestamp=0.0,
        face_detected=True,
        tracking_state=TrackingState.TRACKED,
        bounding_box=None,
        target_expression=ExpressionLabel.SMILE,
        detected_expression=ExpressionLabel.SMILE,
        match_score=0.9,
        validation_status=ValidationStatus.IDLE,
    )
    mp = MultiplayerDetectionResult(
        session_id=sid,
        frame_id=1,
        timestamp=0.0,
        registered_player_count=1,
        detected_face_count=1,
        assigned_player_count=1,
        ready_player_count=1,
        all_players_ready=True,
        player_results=(pr,),
    )
    out = draw_multiplayer_overlays(frame, mp, slot_colors={1: "#FF0000"}, show_fps=True)
    assert out.shape == frame.shape


@pytest.mark.parametrize("players", [2, 3, 4])
def test_assignment_still_green(players: int) -> None:
    from src.multiplayer.multiplayer_manager import MultiplayerManager
    from src.multiplayer.multiplayer_session import PlayerRegistration

    config = MultiplayerConfig.from_settings(Settings())
    manager = MultiplayerManager(config=config)
    regs = [
        PlayerRegistration(player_name=f"Player{i}", capture_consent=False)
        for i in range(1, players + 1)
    ]
    session = manager.register_players(regs)
    assert len(session.slots) == players
