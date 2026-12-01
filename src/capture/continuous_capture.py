"""Continuous in-round reaction capture with consent and rate limits."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

import numpy as np

from src.ai.detection_result import BoundingBox, DetectionResult
from src.capture.capture_deduplicator import CaptureDeduplicator
from src.capture.capture_writer import CaptureWriter, _WriteJob
from src.capture.reaction_moment import CaptureReason, ReactionMoment
from src.core.enums import ExpressionLabel, ValidationStatus


def _moment_dir(
    capture_root: Path,
    session_id: UUID,
    player_id: UUID,
    round_number: int,
    target: ExpressionLabel,
) -> Path:
  return (
    capture_root
    / f"session_{session_id}"
    / f"player_{player_id}"
    / f"round_{round_number:03d}_{target.value}"
  )


def _moment_filename(reason: CaptureReason, frame_id: int) -> str:
  return f"{reason.value}_{frame_id:06d}.jpg"


@dataclass
class ContinuousCaptureController:
  """Samples frames during a round and emits moments to the async writer."""

  session_id: UUID
  player_id: UUID
  capture_root: Path
  consent: bool = False
  interval_ms: int = 450
  max_per_round: int = 12
  capture_failed_attempts: bool = True
  padding: float = 0.25
  jpeg_quality: int = 85
  min_frame_gap_ms: int = 100
  score_similarity_threshold: float = 0.02
  expression_change_min_gap_ms: int = 250
  expression_change_stable_frames: int = 3

  _writer: CaptureWriter = field(init=False, repr=False)
  _dedupe: CaptureDeduplicator = field(init=False, repr=False)
  _active_round: int | None = field(default=None, init=False, repr=False)
  _active_target: ExpressionLabel | None = field(default=None, init=False, repr=False)
  _round_started_at: float | None = field(default=None, init=False, repr=False)
  _last_periodic_ms: int = field(default=-10_000, init=False, repr=False)
  _frame_seq: int = field(default=0, init=False, repr=False)
  _capture_count: int = field(default=0, init=False, repr=False)
  _moments: list[ReactionMoment] = field(default_factory=list, init=False, repr=False)
  _pending_jobs: list[_WriteJob] = field(default_factory=list, init=False, repr=False)
  _last_detected: ExpressionLabel | None = field(default=None, init=False, repr=False)
  _stable_candidate: ExpressionLabel | None = field(default=None, init=False, repr=False)
  _stable_count: int = field(default=0, init=False, repr=False)
  _last_expression_change_ms: int = field(default=-10_000, init=False, repr=False)
  _peak_score: float = field(default=-1.0, init=False, repr=False)
  _peak_frame: np.ndarray | None = field(default=None, init=False, repr=False)
  _peak_box: BoundingBox | None = field(default=None, init=False, repr=False)
  _peak_detected: str | None = field(default=None, init=False, repr=False)
  _peak_frame_id: int = field(default=0, init=False, repr=False)
  _first_attempt_done: bool = field(default=False, init=False, repr=False)
  _peak_committed: bool = field(default=False, init=False, repr=False)

  def __post_init__(self) -> None:
    self._writer = CaptureWriter(padding=self.padding, quality=self.jpeg_quality)
    self._dedupe = CaptureDeduplicator(
      min_frame_gap_ms=self.min_frame_gap_ms,
      score_similarity_threshold=self.score_similarity_threshold,
    )

  def set_consent(self, consent: bool) -> None:
    self.consent = consent

  def close(self) -> None:
    """Harvest finished jobs quickly; finish writer drain off the UI thread."""
    import threading

    self._flush_jobs(budget_s=0.0)
    writer = self._writer

    def _drain() -> None:
      writer.close(drain=True)

    threading.Thread(target=_drain, name="capture-close", daemon=True).start()

  def begin_round(self, round_number: int, target: ExpressionLabel) -> None:
    # Harvest finished writes without stalling the UI on a deep JPEG queue.
    self._flush_jobs(budget_s=0.0)
    self._active_round = round_number
    self._active_target = target
    self._round_started_at = time.monotonic()
    self._last_periodic_ms = -self.interval_ms
    self._frame_seq = 0
    self._capture_count = 0
    self._moments.clear()
    self._pending_jobs.clear()
    self._last_detected = None
    self._stable_candidate = None
    self._stable_count = 0
    self._last_expression_change_ms = -10_000
    self._peak_score = -1.0
    self._peak_frame = None
    self._peak_box = None
    self._peak_detected = None
    self._peak_frame_id = 0
    self._first_attempt_done = False
    self._peak_committed = False
    self._dedupe.reset()

  def observe(
    self,
    result: DetectionResult,
    clean_frame: np.ndarray | None,
    *,
    now: float | None = None,
  ) -> None:
    if not self.consent or self._active_round is None or self._active_target is None:
      return
    if clean_frame is None or not result.face_detected or result.bounding_box is None:
      return

    current = now if now is not None else time.monotonic()
    elapsed_ms = int((current - (self._round_started_at or current)) * 1000.0)
    self._frame_seq += 1
    frame_id = self._frame_seq

    if self._capture_count == 0:
      self._try_capture(
        CaptureReason.ROUND_START,
        frame_id=frame_id,
        elapsed_ms=elapsed_ms,
        match_score=result.match_score,
        frame=clean_frame,
        box=result.bounding_box,
        detected=(
          result.detected_expression.value
          if result.detected_expression is not None
          else None
        ),
        force=True,
      )

    detected = result.detected_expression
    self._maybe_capture_expression_change(
      detected=detected,
      frame_id=frame_id,
      elapsed_ms=elapsed_ms,
      match_score=result.match_score,
      frame=clean_frame,
      box=result.bounding_box,
    )

    if (
      not self._first_attempt_done
      and result.validation_status
      in {ValidationStatus.HOLDING, ValidationStatus.CORRECT, ValidationStatus.INCORRECT}
    ):
      self._first_attempt_done = True
      self._try_capture(
        CaptureReason.FIRST_ATTEMPT,
        frame_id=frame_id,
        elapsed_ms=elapsed_ms,
        match_score=result.match_score,
        frame=clean_frame,
        box=result.bounding_box,
        detected=detected.value if detected else None,
        force=True,
      )

    # Track best peak in memory only; commit a single JPEG at round end.
    if result.match_score > self._peak_score:
      self._peak_score = result.match_score
      self._peak_frame = clean_frame.copy()
      self._peak_box = result.bounding_box
      self._peak_detected = detected.value if detected else None
      self._peak_frame_id = frame_id

    if (
      self.capture_failed_attempts
      and result.validation_status == ValidationStatus.INCORRECT
    ):
      self._try_capture(
        CaptureReason.FAILURE,
        frame_id=frame_id,
        elapsed_ms=elapsed_ms,
        match_score=result.match_score,
        frame=clean_frame,
        box=result.bounding_box,
        detected=detected.value if detected else None,
      )

    if elapsed_ms - self._last_periodic_ms >= self.interval_ms:
      self._last_periodic_ms = elapsed_ms
      self._try_capture(
        CaptureReason.PERIODIC,
        frame_id=frame_id,
        elapsed_ms=elapsed_ms,
        match_score=result.match_score,
        frame=clean_frame,
        box=result.bounding_box,
        detected=detected.value if detected else None,
      )

  def mark_success(
    self,
    *,
    frame: np.ndarray | None = None,
    box: BoundingBox | None = None,
    match_score: float | None = None,
  ) -> None:
    if not self.consent or self._active_round is None:
      return
    self._commit_peak()
    job = self._queue_moment(
      CaptureReason.SUCCESS,
      frame_id=self._frame_seq + 1,
      match_score=match_score,
      frame=frame,
      box=box,
      detected=None,
      force=True,
    )
    # Prefer the terminal still; never block the UI on the JPEG backlog.
    self._flush_jobs(prefer=job, budget_s=0.05)

  def mark_timeout(
    self,
    *,
    frame: np.ndarray | None = None,
    box: BoundingBox | None = None,
    match_score: float | None = None,
  ) -> None:
    if not self.consent or self._active_round is None:
      return
    self._commit_peak()
    score = match_score if match_score is not None else (
      self._peak_score if self._peak_score >= 0 else None
    )
    job = None
    if frame is not None:
      job = self._queue_moment(
        CaptureReason.TIMEOUT,
        frame_id=self._frame_seq + 1,
        match_score=score,
        frame=frame,
        box=box,
        detected=None,
        force=True,
      )
    self._flush_jobs(prefer=job, budget_s=0.05)

  def mark_failure(
    self,
    *,
    frame: np.ndarray | None = None,
    box: BoundingBox | None = None,
    match_score: float | None = None,
  ) -> None:
    if not self.consent or self._active_round is None:
      return
    self._commit_peak()
    job = None
    if frame is not None:
      job = self._queue_moment(
        CaptureReason.FAILURE,
        frame_id=self._frame_seq + 1,
        match_score=match_score,
        frame=frame,
        box=box,
        detected=None,
        force=True,
      )
    self._flush_jobs(prefer=job, budget_s=0.05)

  def moments(self) -> tuple[ReactionMoment, ...]:
    # Non-blocking harvest; unfinished jobs remain pending for a later flush/close.
    self._flush_jobs(budget_s=0.0)
    return tuple(self._moments)

  def _maybe_capture_expression_change(
    self,
    *,
    detected: ExpressionLabel | None,
    frame_id: int,
    elapsed_ms: int,
    match_score: float | None,
    frame: np.ndarray,
    box: BoundingBox,
  ) -> None:
    if detected is None:
      return
    if detected != self._stable_candidate:
      self._stable_candidate = detected
      self._stable_count = 1
      return
    self._stable_count += 1
    if self._stable_count < self.expression_change_stable_frames:
      return
    if detected == self._last_detected:
      return
    if elapsed_ms - self._last_expression_change_ms < self.expression_change_min_gap_ms:
      return
    self._last_detected = detected
    self._last_expression_change_ms = elapsed_ms
    self._try_capture(
      CaptureReason.EXPRESSION_CHANGE,
      frame_id=frame_id,
      elapsed_ms=elapsed_ms,
      match_score=match_score,
      frame=frame,
      box=box,
      detected=detected.value,
    )

  def _commit_peak(self) -> _WriteJob | None:
    if self._peak_committed or self._peak_frame is None or self._peak_score < 0:
      return None
    job = self._queue_moment(
      CaptureReason.PEAK_EXPRESSION,
      frame_id=self._peak_frame_id or (self._frame_seq + 1),
      match_score=self._peak_score,
      frame=self._peak_frame,
      box=self._peak_box,
      detected=self._peak_detected,
      force=True,
    )
    if job is not None:
      self._peak_committed = True
    return job

  def _try_capture(
    self,
    reason: CaptureReason,
    *,
    frame_id: int,
    elapsed_ms: int,
    match_score: float | None,
    frame: np.ndarray,
    box: BoundingBox,
    detected: str | None,
    force: bool = False,
  ) -> _WriteJob | None:
    if not self._can_capture_more(reason):
      return None
    if not force and self._dedupe.should_skip(
      frame_id=frame_id,
      elapsed_ms=elapsed_ms,
      match_score=match_score,
      force=force,
    ):
      return None
    job = self._queue_moment(
      reason,
      frame_id=frame_id,
      match_score=match_score,
      frame=frame,
      box=box,
      detected=detected,
      force=force,
    )
    if job is not None and not force:
      self._dedupe.record(
        frame_id=frame_id, elapsed_ms=elapsed_ms, match_score=match_score
      )
    return job

  def _queue_moment(
    self,
    reason: CaptureReason,
    *,
    frame_id: int,
    match_score: float | None,
    frame: np.ndarray | None,
    box: BoundingBox | None,
    detected: str | None,
    force: bool,
  ) -> _WriteJob | None:
    if not self.consent or self._active_round is None or self._active_target is None:
      return None
    if not self._can_capture_more(reason):
      return None

    dest_dir = _moment_dir(
      self.capture_root,
      self.session_id,
      self.player_id,
      self._active_round,
      self._active_target,
    )
    dest = dest_dir / _moment_filename(reason, frame_id)

    if frame is None:
      return None
    write_box = box
    if write_box is None:
      # Center box fallback so timeout/fail still produce a photo with consent.
      write_box = BoundingBox(x_min=0.25, y_min=0.15, x_max=0.75, y_max=0.85)

    job = self._writer.enqueue(
      dest=dest,
      frame=frame,
      box=write_box,
      reason=reason,
      round_number=self._active_round,
      target_expression=self._active_target.value,
      match_score=match_score,
      frame_id=frame_id,
      detected_expression=detected,
      captured_at_monotonic=time.monotonic(),
    )
    if job is None:
      return None
    self._pending_jobs.append(job)
    self._capture_count += 1
    return job

  def _can_capture_more(self, reason: CaptureReason) -> bool:
    if self._capture_count < self.max_per_round:
      return True
    return reason in {
      CaptureReason.SUCCESS,
      CaptureReason.TIMEOUT,
      CaptureReason.PEAK_EXPRESSION,
    }

  def _flush_jobs(
    self,
    *,
    prefer: _WriteJob | None = None,
    budget_s: float = 0.0,
  ) -> None:
    """Collect finished write jobs without blocking the UI for seconds per JPEG.

    Previously each pending job waited up to 5s, which froze gameplay by mid/late
    rounds once continuous capture filled the writer queue (felt like a stop around
    round 8). Default budget is zero (harvest only); terminal stills may wait briefly.
    """
    deadline = time.monotonic() + max(0.0, float(budget_s))
    if prefer is not None and prefer in self._pending_jobs and budget_s > 0:
      remaining = max(0.0, deadline - time.monotonic())
      prefer.done.wait(timeout=remaining)

    still_pending: list[_WriteJob] = []
    for job in self._pending_jobs:
      if not job.done.is_set() and budget_s > 0:
        remaining = deadline - time.monotonic()
        if remaining > 0:
          job.done.wait(timeout=remaining)
      if job.done.is_set():
        if job.moment is not None and job.moment.path.is_file():
          self._moments.append(job.moment)
      else:
        still_pending.append(job)
    self._pending_jobs = still_pending
