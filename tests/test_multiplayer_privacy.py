"""Privacy checks for multiplayer capture storage layout."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import numpy as np

from config.settings import Settings
from src.ai.detection_result import BoundingBox
from src.capture.multiplayer_capture import MultiplayerCapture, round_capture_filename
from src.core.enums import ExpressionLabel
from src.multiplayer.multiplayer_config import MultiplayerConfig


def test_captures_isolated_per_session_and_slot(tmp_path: Path) -> None:
    base = MultiplayerConfig.from_settings(Settings())
    config = replace(base, multiplayer_capture_dir=tmp_path)
    session_a = uuid4()
    session_b = uuid4()
    cap_a = MultiplayerCapture(session_id=session_a, config=config)
    cap_b = MultiplayerCapture(session_id=session_b, config=config)
    frame = np.zeros((100, 100, 3), dtype=np.uint8)
    box = BoundingBox(0.2, 0.2, 0.8, 0.8)
    tid = uuid4()

    path_a = cap_a.capture_test(
        slot_number=1,
        frame=frame,
        bounding_box=box,
        track_id=tid,
        assigned_track_id=tid,
        capture_consent=True,
    )
    path_b = cap_b.capture_test(
        slot_number=3,
        frame=frame,
        bounding_box=box,
        track_id=tid,
        assigned_track_id=tid,
        capture_consent=True,
    )
    assert path_a is not None and path_b is not None
    assert f"session_{session_a}" in str(path_a)
    assert f"session_{session_b}" in str(path_b)
    assert path_a.parent.name == "player_001"
    assert path_b.parent.name == "player_003"
    assert path_a.read_bytes() != b""
    assert not (tmp_path / f"session_{session_a}" / "player_003").exists()


def test_competitive_paths_per_player_round(tmp_path: Path) -> None:
    base = MultiplayerConfig.from_settings(Settings())
    config = replace(
        base,
        multiplayer_capture_dir=tmp_path,
        enable_reaction_capture=True,
    )
    session = uuid4()
    cap = MultiplayerCapture(session_id=session, config=config)
    frame = np.zeros((80, 80, 3), dtype=np.uint8)
    box = BoundingBox(0.2, 0.2, 0.8, 0.8)
    tid = uuid4()
    path = cap.capture_round_reaction(
        slot_number=2,
        round_number=4,
        target_expression=ExpressionLabel.SCREAM,
        outcome="success",
        frame=frame,
        bounding_box=box,
        track_id=tid,
        assigned_track_id=tid,
        capture_consent=True,
    )
    assert path is not None
    assert path == tmp_path / f"session_{session}" / "player_002" / round_capture_filename(
        4, ExpressionLabel.SCREAM
    )
