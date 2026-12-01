"""Moment selection for PDFs and legacy capture_path."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from src.capture.moment_selector import MomentSelector
from src.capture.reaction_moment import CaptureMomentRecord, CaptureReason
from src.core.enums import RoundResultStatus


def _record(reason: CaptureReason, name: str, score: float) -> CaptureMomentRecord:
    return CaptureMomentRecord(
        path=Path("/tmp") / name,
        reason=reason.value,
        captured_at=datetime.now(UTC),
        match_score=score,
        frame_id=1,
    )


def test_representative_prefers_success(tmp_path: Path) -> None:
    success = tmp_path / "ok.jpg"
    peak = tmp_path / "peak.jpg"
    success.write_bytes(b"jpeg")
    peak.write_bytes(b"jpeg")
    moments = (
        CaptureMomentRecord(
            path=peak,
            reason=CaptureReason.PEAK_EXPRESSION.value,
            captured_at=datetime.now(UTC),
            match_score=0.9,
            frame_id=2,
        ),
        CaptureMomentRecord(
            path=success,
            reason=CaptureReason.SUCCESS.value,
            captured_at=datetime.now(UTC),
            match_score=0.85,
            frame_id=3,
        ),
    )
    rep = MomentSelector.representative_path(
        moments, result_status=RoundResultStatus.CORRECT
    )
    assert rep == success


def test_chronological_order(tmp_path: Path) -> None:
    first = tmp_path / "a.jpg"
    second = tmp_path / "b.jpg"
    first.write_bytes(b"1")
    second.write_bytes(b"2")
    t0 = datetime(2020, 1, 1, tzinfo=UTC)
    t1 = datetime(2020, 1, 2, tzinfo=UTC)
    ordered = MomentSelector.chronological_with_files(
        (
            CaptureMomentRecord(
                path=second,
                reason=CaptureReason.PERIODIC.value,
                captured_at=t1,
                match_score=0.5,
                frame_id=2,
            ),
            CaptureMomentRecord(
                path=first,
                reason=CaptureReason.ROUND_START.value,
                captured_at=t0,
                match_score=0.4,
                frame_id=1,
            ),
        )
    )
    assert ordered[0].path == first
    assert ordered[1].path == second


def test_no_fabrication_when_files_missing() -> None:
    moments = (_record(CaptureReason.SUCCESS, f"missing_{uuid4()}.jpg", 0.9),)
    assert MomentSelector.representative_path(
        moments, result_status=RoundResultStatus.CORRECT
    ) is None