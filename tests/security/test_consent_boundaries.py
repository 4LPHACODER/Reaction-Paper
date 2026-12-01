"""Consent and privacy boundaries (wraps core privacy tests)."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import numpy as np

from config.settings import Settings
from src.ai.detection_result import BoundingBox, DetectionResult
from src.capture.capture_manager import CaptureManager
from src.capture.multiplayer_capture import MultiplayerCapture
from src.core.enums import ExpressionLabel, TrackingStatus, ValidationStatus
from src.multiplayer.multiplayer_config import MultiplayerConfig


def test_pdf_privacy_placeholder_regression(tmp_path: Path) -> None:
    pytest = __import__("pytest")
    pytest.importorskip("pypdf")
    from tests.test_report_privacy import test_no_consent_uses_placeholder_text

    test_no_consent_uses_placeholder_text(tmp_path)


def test_single_player_capture_requires_consent(tmp_path: Path) -> None:
    session = uuid4()
    cap = CaptureManager(session_id=session, capture_root=tmp_path, consent=False)
    frame = np.zeros((64, 64, 3), dtype=np.uint8)
    cap.begin_round(1, ExpressionLabel.SMILE)
    cap.observe_detection(
        DetectionResult(
            timestamp=0.0,
            face_detected=True,
            face_count=1,
            tracking_status=TrackingStatus.TRACKING,
            bounding_box=BoundingBox(0.1, 0.1, 0.9, 0.9),
            detected_expression=ExpressionLabel.SMILE,
            match_score=0.9,
            target_expression=ExpressionLabel.SMILE,
            validation_status=ValidationStatus.CORRECT,
        ),
        frame,
    )
    path = cap.capture_success(1, ExpressionLabel.SMILE)
    assert path is None
    assert not (tmp_path / f"session_{session}").exists()


def test_multiplayer_capture_skips_without_consent(tmp_path: Path) -> None:
    base = MultiplayerConfig.from_settings(Settings())
    config = replace(base, multiplayer_capture_dir=tmp_path)
    cap = MultiplayerCapture(session_id=uuid4(), config=config)
    frame = np.zeros((80, 80, 3), dtype=np.uint8)
    box = BoundingBox(0.2, 0.2, 0.8, 0.8)
    tid = uuid4()
    path = cap.capture_test(
        slot_number=1,
        frame=frame,
        bounding_box=box,
        track_id=tid,
        assigned_track_id=tid,
        capture_consent=False,
    )
    assert path is None


def test_report_repository_rejects_escape_pdf_in_metadata(tmp_path: Path) -> None:
    from src.reports.report_builder import from_game_result
    from src.reports.report_config import ReportConfig
    from src.reports.report_repository import ReportRepository
    from tests.test_report_repository import _game, _pdf

    reports_root = tmp_path / "reports"
    meta_root = tmp_path / "metadata"
    repo = ReportRepository(reports_root, meta_root)
    data = from_game_result(_game(tmp_path), config=ReportConfig())
    managed = repo.save_pdf(_pdf(tmp_path / "managed.pdf"), data, kind="game")

    outside = tmp_path / "outside.pdf"
    outside.write_bytes(b"%PDF-outside")

    meta_path = meta_root / f"report_{data.report_id}.json"
    payload = json.loads(meta_path.read_text(encoding="utf-8"))
    payload["pdf_path"] = str(outside)
    meta_path.write_text(json.dumps(payload), encoding="utf-8")

    assert outside.is_file()
    assert managed.is_file()
    repo.delete_report(data.report_id)
    assert outside.is_file()
    assert not managed.is_file()