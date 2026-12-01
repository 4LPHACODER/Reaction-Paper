"""Download filename helpers for Reaction Paper Save As."""

from __future__ import annotations

from src.reports.download_filename import (
    face_reaction_pdf_filename,
    sanitize_player_name_for_filename,
)


def test_face_reaction_pdf_filename_uses_player() -> None:
    assert face_reaction_pdf_filename("Cael") == "Face_Reaction_Cael.pdf"


def test_sanitize_strips_path_chars() -> None:
    assert ".." not in sanitize_player_name_for_filename("a/../b")
    assert face_reaction_pdf_filename(None) == "Face_Reaction_Player.pdf"
    assert face_reaction_pdf_filename("  ") == "Face_Reaction_Player.pdf"


def test_capture_timeout_saves_with_consent(tmp_path) -> None:
    from uuid import uuid4

    import numpy as np

    from src.ai.detection_result import BoundingBox, DetectionResult
    from src.capture.capture_manager import CaptureManager
    from src.core.enums import ExpressionLabel

    manager = CaptureManager(
        session_id=uuid4(),
        capture_root=tmp_path,
        consent=True,
        player_id=uuid4(),
        continuous=None,
    )
    manager.begin_round(1, ExpressionLabel.SMILE)
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    frame[:] = (40, 80, 120)
    from src.core.enums import TrackingStatus

    result = DetectionResult(
        timestamp=1.0,
        face_detected=True,
        face_count=1,
        tracking_status=TrackingStatus.TRACKING,
        bounding_box=BoundingBox(0.2, 0.2, 0.8, 0.8),
        match_score=0.2,
    )
    manager.observe_detection(result, frame)
    path = manager.capture_timeout(1, ExpressionLabel.SMILE)
    assert path is not None
    assert path.is_file()
