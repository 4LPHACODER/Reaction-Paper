"""Continuous reaction capture controller tests."""

from __future__ import annotations

import time
from pathlib import Path
from uuid import uuid4

import numpy as np

from src.ai.detection_result import BoundingBox, DetectionResult
from src.capture.capture_deduplicator import CaptureDeduplicator
from src.capture.continuous_capture import ContinuousCaptureController
from src.capture.reaction_moment import CaptureReason
from src.core.enums import ExpressionLabel, TrackingStatus, ValidationStatus


def _frame() -> np.ndarray:
    return np.zeros((120, 160, 3), dtype=np.uint8)


def _detection(
    *,
    match: float = 0.82,
    status: ValidationStatus = ValidationStatus.HOLDING,
    detected: ExpressionLabel = ExpressionLabel.SMILE,
) -> DetectionResult:
    return DetectionResult(
        timestamp=time.monotonic(),
        face_detected=True,
        face_count=1,
        tracking_status=TrackingStatus.TRACKING,
        bounding_box=BoundingBox(0.25, 0.25, 0.75, 0.75),
        detected_expression=detected,
        match_score=match,
        target_expression=ExpressionLabel.SMILE,
        validation_status=status,
    )


def test_consent_blocks_writes(tmp_path: Path) -> None:
    ctrl = ContinuousCaptureController(
        session_id=uuid4(),
        player_id=uuid4(),
        capture_root=tmp_path,
        consent=False,
        interval_ms=50,
        max_per_round=10,
    )
    ctrl.begin_round(1, ExpressionLabel.SMILE)
    ctrl.observe(_detection(), _frame())
    ctrl.mark_success(frame=_frame(), box=BoundingBox(0.25, 0.25, 0.75, 0.75))
    assert ctrl.moments() == ()
    ctrl.close()


def test_max_per_round_bound(tmp_path: Path) -> None:
    ctrl = ContinuousCaptureController(
        session_id=uuid4(),
        player_id=uuid4(),
        capture_root=tmp_path,
        consent=True,
        interval_ms=1,
        max_per_round=3,
        min_frame_gap_ms=0,
        expression_change_stable_frames=1,
        expression_change_min_gap_ms=0,
    )
    ctrl.begin_round(1, ExpressionLabel.SMILE)
    for i in range(10):
        ctrl.observe(_detection(match=0.5 + i * 0.01), _frame())
    # Peak is held in memory until mark_*; mid-round count should stay capped.
    assert ctrl._capture_count <= 3  # noqa: SLF001
    ctrl.mark_success(frame=_frame(), box=BoundingBox(0.25, 0.25, 0.75, 0.75))
    time.sleep(0.2)
    moments = ctrl.moments()
    # Cap allows terminal + peak beyond mid-round max.
    assert len(moments) <= 5
    ctrl.close()


def test_flush_jobs_respects_time_budget(tmp_path: Path) -> None:
    """UI must not wait 5s×N for every pending JPEG (mid-run freeze)."""
    ctrl = ContinuousCaptureController(
        session_id=uuid4(),
        player_id=uuid4(),
        capture_root=tmp_path,
        consent=True,
        interval_ms=1,
        max_per_round=20,
        min_frame_gap_ms=0,
    )
    ctrl.begin_round(1, ExpressionLabel.SMILE)
    for i in range(8):
        ctrl.observe(_detection(match=0.5 + i * 0.02), _frame())

    started = time.monotonic()
    ctrl._flush_jobs(budget_s=0.05)  # noqa: SLF001
    elapsed = time.monotonic() - started
    assert elapsed < 1.0
    ctrl.close()


def test_moments_harvest_is_nonblocking(tmp_path: Path) -> None:
    ctrl = ContinuousCaptureController(
        session_id=uuid4(),
        player_id=uuid4(),
        capture_root=tmp_path,
        consent=True,
        interval_ms=1,
        max_per_round=20,
        min_frame_gap_ms=0,
    )
    ctrl.begin_round(1, ExpressionLabel.SMILE)
    for i in range(6):
        ctrl.observe(_detection(match=0.5 + i * 0.02), _frame())
    started = time.monotonic()
    _ = ctrl.moments()
    assert time.monotonic() - started < 0.25
    ctrl.close()


def test_single_peak_committed_at_round_end(tmp_path: Path) -> None:
    ctrl = ContinuousCaptureController(
        session_id=uuid4(),
        player_id=uuid4(),
        capture_root=tmp_path,
        consent=True,
        interval_ms=10_000,
        max_per_round=20,
        min_frame_gap_ms=0,
        expression_change_stable_frames=99,
    )
    ctrl.begin_round(1, ExpressionLabel.SMILE)
    for i in range(5):
        ctrl.observe(_detection(match=0.4 + i * 0.1), _frame())
    # No peak JPEG enqueued mid-round.
    assert all(j.reason != CaptureReason.PEAK_EXPRESSION for j in ctrl._pending_jobs)  # noqa: SLF001
    assert ctrl._peak_score > 0  # noqa: SLF001
    ctrl.mark_success(frame=_frame(), box=BoundingBox(0.25, 0.25, 0.75, 0.75))
    peak_jobs = [j for j in ctrl._pending_jobs if j.reason == CaptureReason.PEAK_EXPRESSION]  # noqa: SLF001
    # Peak may already have finished; check committed flag.
    assert ctrl._peak_committed is True  # noqa: SLF001
    ctrl.close()
    assert peak_jobs or any(m.reason == CaptureReason.PEAK_EXPRESSION for m in ctrl._moments)  # noqa: SLF001


def test_expression_change_debounced(tmp_path: Path) -> None:
    ctrl = ContinuousCaptureController(
        session_id=uuid4(),
        player_id=uuid4(),
        capture_root=tmp_path,
        consent=True,
        interval_ms=10_000,
        max_per_round=20,
        min_frame_gap_ms=0,
        expression_change_stable_frames=3,
        expression_change_min_gap_ms=250,
    )
    ctrl.begin_round(1, ExpressionLabel.SMILE)
    # ROUND_START on first frame.
    ctrl.observe(_detection(detected=ExpressionLabel.SMILE), _frame())
    # Flicker labels for 1–2 frames — should not enqueue expression_change.
    ctrl.observe(_detection(detected=ExpressionLabel.ANGRY), _frame())
    ctrl.observe(_detection(detected=ExpressionLabel.SAD), _frame())
    expr_jobs = [
        j for j in ctrl._pending_jobs if j.reason == CaptureReason.EXPRESSION_CHANGE  # noqa: SLF001
    ]
    assert expr_jobs == []
    # Stable ANGRY for 3 frames → one expression_change.
    for _ in range(3):
        ctrl.observe(_detection(detected=ExpressionLabel.ANGRY), _frame())
    expr_jobs = [
        j for j in ctrl._pending_jobs if j.reason == CaptureReason.EXPRESSION_CHANGE  # noqa: SLF001
    ]
    assert len(expr_jobs) == 1
    ctrl.close()


def test_deduplicator_skips_similar_frames() -> None:
    dedupe = CaptureDeduplicator(min_frame_gap_ms=100, score_similarity_threshold=0.05)
    assert dedupe.should_skip(frame_id=1, elapsed_ms=0, match_score=0.8) is False
    dedupe.record(frame_id=1, elapsed_ms=0, match_score=0.8)
    assert dedupe.should_skip(frame_id=2, elapsed_ms=30, match_score=0.81) is True
    assert dedupe.should_skip(frame_id=1, elapsed_ms=200, match_score=0.81) is True
