"""Tests for multiplayer per-player test and competitive captures."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import numpy as np
import pytest

from config.settings import Settings
from src.ai.detection_result import BoundingBox
from src.capture.multiplayer_capture import (
    MultiplayerCapture,
    MultiplayerCaptureError,
    round_capture_filename,
)
from src.core.enums import ExpressionLabel
from src.multiplayer.multiplayer_config import MultiplayerConfig


def _frame() -> np.ndarray:
    return np.zeros((120, 160, 3), dtype=np.uint8)


def _capture(tmp_path: Path) -> MultiplayerCapture:
    base = MultiplayerConfig.from_settings(Settings())
    config = replace(
        base,
        multiplayer_capture_dir=tmp_path,
        require_individual_capture_consent=True,
        enable_reaction_capture=True,
        capture_correct_reactions=True,
        capture_failed_reactions=True,
        capture_timeout_reactions=True,
    )
    return MultiplayerCapture(session_id=uuid4(), config=config)


def test_capture_without_consent_skips(tmp_path: Path) -> None:
    cap = _capture(tmp_path)
    tid = uuid4()
    path = cap.capture_test(
        slot_number=1,
        frame=_frame(),
        bounding_box=BoundingBox(0.25, 0.25, 0.75, 0.75),
        track_id=tid,
        assigned_track_id=tid,
        capture_consent=False,
    )
    assert path is None
    assert not list(cap.session_dir.rglob("*.jpg"))


def test_capture_with_consent_writes(tmp_path: Path) -> None:
    cap = _capture(tmp_path)
    tid = uuid4()
    path = cap.capture_test(
        slot_number=2,
        frame=_frame(),
        bounding_box=BoundingBox(0.2, 0.2, 0.7, 0.7),
        track_id=tid,
        assigned_track_id=tid,
        capture_consent=True,
    )
    assert path is not None
    assert path.parent.name == "player_002"
    assert path.name.startswith("test_capture_")
    assert path.is_file()


def test_wrong_track_rejected(tmp_path: Path) -> None:
    cap = _capture(tmp_path)
    with pytest.raises(MultiplayerCaptureError):
        cap.capture_test(
            slot_number=1,
            frame=_frame(),
            bounding_box=BoundingBox(0.25, 0.25, 0.75, 0.75),
            track_id=uuid4(),
            assigned_track_id=uuid4(),
            capture_consent=True,
        )


def test_overlap_rejected(tmp_path: Path) -> None:
    cap = _capture(tmp_path)
    tid = uuid4()
    box = BoundingBox(0.25, 0.25, 0.75, 0.75)
    with pytest.raises(MultiplayerCaptureError):
        cap.capture_test(
            slot_number=1,
            frame=_frame(),
            bounding_box=box,
            track_id=tid,
            assigned_track_id=tid,
            capture_consent=True,
            other_boxes=(BoundingBox(0.3, 0.3, 0.8, 0.8),),
            overlap_threshold=0.01,
        )


def test_round_capture_writes_expected_path(tmp_path: Path) -> None:
    cap = _capture(tmp_path)
    tid = uuid4()
    path = cap.capture_round_reaction(
        slot_number=1,
        round_number=3,
        target_expression=ExpressionLabel.SMILE,
        outcome="success",
        frame=_frame(),
        bounding_box=BoundingBox(0.2, 0.2, 0.75, 0.75),
        track_id=tid,
        assigned_track_id=tid,
        capture_consent=True,
    )
    assert path is not None
    assert path.name == round_capture_filename(3, ExpressionLabel.SMILE)
    assert path.parent.name == "player_001"


def test_round_capture_disabled_by_outcome_flag(tmp_path: Path) -> None:
    base = MultiplayerConfig.from_settings(Settings())
    config = replace(
        base,
        multiplayer_capture_dir=tmp_path,
        enable_reaction_capture=True,
        capture_correct_reactions=False,
    )
    cap = MultiplayerCapture(session_id=uuid4(), config=config)
    tid = uuid4()
    path = cap.capture_round_reaction(
        slot_number=1,
        round_number=1,
        target_expression=ExpressionLabel.SMILE,
        outcome="success",
        frame=_frame(),
        bounding_box=BoundingBox(0.2, 0.2, 0.75, 0.75),
        track_id=tid,
        assigned_track_id=tid,
        capture_consent=True,
    )
    assert path is None


def test_provisional_commit_and_cleanup(tmp_path: Path) -> None:
    cap = _capture(tmp_path)
    tid = uuid4()
    prov = cap.capture_round_reaction(
        slot_number=2,
        round_number=5,
        target_expression=ExpressionLabel.ANGRY,
        outcome="failed",
        frame=_frame(),
        bounding_box=BoundingBox(0.15, 0.15, 0.8, 0.8),
        track_id=tid,
        assigned_track_id=tid,
        capture_consent=True,
        provisional=True,
    )
    assert prov is not None
    assert "provisional" in prov.parts
    final = cap.player_dir(2) / round_capture_filename(5, ExpressionLabel.ANGRY)
    assert not final.exists()
    promoted = cap.commit_round_captures(
        round_number=5,
        target_expression=ExpressionLabel.ANGRY,
        slot_numbers=(2,),
    )
    assert len(promoted) == 1
    assert final.is_file()
    assert not prov.exists()

    tid2 = uuid4()
    prov2 = cap.capture_round_reaction(
        slot_number=1,
        round_number=7,
        target_expression=ExpressionLabel.SAD,
        outcome="timeout",
        frame=_frame(),
        bounding_box=BoundingBox(0.2, 0.2, 0.7, 0.7),
        track_id=tid2,
        assigned_track_id=tid2,
        capture_consent=True,
        provisional=True,
    )
    assert prov2 is not None
    cap.cleanup_provisional_captures(
        round_number=7,
        target_expression=ExpressionLabel.SAD,
        slot_numbers=(1,),
    )
    assert not prov2.exists()
