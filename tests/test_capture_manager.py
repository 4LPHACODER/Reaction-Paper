"""Tests for consent-gated capture pipeline."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import numpy as np
import pytest

from src.ai.detection_result import BoundingBox, DetectionResult
from src.capture import face_cropper
from src.capture.capture_manager import CaptureManager
from src.core.enums import ExpressionLabel, TrackingStatus, ValidationStatus


def _frame() -> np.ndarray:
    return np.zeros((120, 160, 3), dtype=np.uint8)


def _detection(match: float = 0.9) -> DetectionResult:
    return DetectionResult(
        timestamp=0.0,
        face_detected=True,
        face_count=1,
        tracking_status=TrackingStatus.TRACKING,
        bounding_box=BoundingBox(0.25, 0.25, 0.75, 0.75),
        detected_expression=ExpressionLabel.SMILE,
        match_score=match,
        target_expression=ExpressionLabel.SMILE,
        validation_status=ValidationStatus.CORRECT,
    )


def test_crop_clamps_and_rejects_empty() -> None:
    frame = _frame()
    crop = face_cropper.crop_face(frame, BoundingBox(0.0, 0.0, 0.2, 0.2))
    assert crop.shape[0] > 0 and crop.shape[1] > 0

    with pytest.raises(face_cropper.EmptyCropError):
        face_cropper.crop_face(frame, BoundingBox(0.5, 0.5, 0.5, 0.5))


def test_capture_without_consent_does_not_write(tmp_path: Path) -> None:
    manager = CaptureManager(
        session_id=uuid4(),
        capture_root=tmp_path,
        consent=False,
    )
    manager.begin_round(1, ExpressionLabel.SMILE)
    manager.observe_detection(_detection(), _frame())
    path = manager.capture_success(1, ExpressionLabel.SMILE, clean_frame=_frame())
    assert path is None
    assert not list(manager.session_dir.glob("*.jpg"))


def test_capture_with_consent_writes_image(tmp_path: Path) -> None:
    manager = CaptureManager(
        session_id=uuid4(),
        capture_root=tmp_path,
        consent=True,
    )
    manager.begin_round(2, ExpressionLabel.ANGRY)
    det = _detection(0.85)
    manager.observe_detection(det, _frame())
    path = manager.capture_success(
        2,
        ExpressionLabel.ANGRY,
        clean_frame=_frame(),
        bounding_box=det.bounding_box,
    )
    assert path is not None
    assert path.name == "round_002_angry.jpg"
    assert path.is_file()
