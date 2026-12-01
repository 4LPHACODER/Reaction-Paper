"""Background JPEG writer so capture never blocks the camera thread."""

from __future__ import annotations

import contextlib
import queue
import threading
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from src.ai.detection_result import BoundingBox
from src.capture import face_cropper
from src.capture.image_storage import save_jpeg_atomic
from src.capture.reaction_moment import CaptureReason, ReactionMoment


@dataclass
class _WriteJob:
  dest: Path
  frame: np.ndarray
  box: BoundingBox
  padding: float
  quality: int
  reason: CaptureReason
  captured_at_monotonic: float
  round_number: int
  target_expression: str
  match_score: float | None
  frame_id: int
  detected_expression: str | None
  pre_cropped: bool = False
  done: threading.Event = field(default_factory=threading.Event)
  moment: ReactionMoment | None = field(default=None, init=False)


class CaptureWriter:
  """Queues face crops; a daemon thread encodes and writes JPEGs."""

  def __init__(self, *, padding: float = 0.25, quality: int = 85, max_queue: int = 16) -> None:
    self._padding = padding
    self._quality = quality
    self._queue: queue.Queue[_WriteJob | None] = queue.Queue(maxsize=max_queue)
    self._thread = threading.Thread(target=self._worker, name="capture-writer", daemon=True)
    self._started = False
    self._closed = False

  def start(self) -> None:
    if self._started:
      return
    self._started = True
    self._thread.start()

  def close(self, *, drain: bool = True) -> None:
    if self._closed:
      return
    self._closed = True
    if drain:
      with contextlib.suppress(queue.Full):
        self._queue.put(None, timeout=0.5)
    if self._thread.is_alive():
      self._thread.join(timeout=2.0)

  def enqueue(
    self,
    *,
    dest: Path,
    frame: np.ndarray,
    box: BoundingBox,
    reason: CaptureReason,
    round_number: int,
    target_expression: str,
    match_score: float | None,
    frame_id: int,
    detected_expression: str | None,
    captured_at_monotonic: float,
    pre_cropped: bool = False,
  ) -> _WriteJob | None:
    if self._closed:
      return None
    if not self._started:
      self.start()
    try:
      if pre_cropped:
        crop = frame.copy()
      else:
        crop = face_cropper.crop_face(frame, box, padding=self._padding)
    except face_cropper.EmptyCropError:
      return None
    job = _WriteJob(
      dest=dest,
      frame=crop,
      box=box,
      padding=self._padding,
      quality=self._quality,
      reason=reason,
      captured_at_monotonic=captured_at_monotonic,
      round_number=round_number,
      target_expression=target_expression,
      match_score=match_score,
      frame_id=frame_id,
      detected_expression=detected_expression,
      pre_cropped=True,
    )
    try:
      self._queue.put_nowait(job)
    except queue.Full:
      return None
    return job

  def _worker(self) -> None:
    while True:
      job = self._queue.get()
      if job is None:
        break
      try:
        # Frame is already a face crop (cropped at enqueue to keep the queue small).
        save_jpeg_atomic(job.dest, job.frame, quality=job.quality)
        from datetime import UTC, datetime

        job.moment = ReactionMoment(
          path=job.dest,
          reason=job.reason,
          captured_at=datetime.now(UTC),
          round_number=job.round_number,
          target_expression=job.target_expression,
          match_score=job.match_score,
          frame_id=job.frame_id,
          detected_expression=job.detected_expression,
        )
      except OSError:
        job.moment = None
      finally:
        job.done.set()
        self._queue.task_done()
