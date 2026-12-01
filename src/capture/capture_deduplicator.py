"""Skip redundant reaction captures within a round."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CaptureDeduplicator:
  """Suppress captures that are temporally or visually redundant."""

  min_frame_gap_ms: int = 100
  score_similarity_threshold: float = 0.02

  _last_frame_id: int | None = field(default=None, init=False, repr=False)
  _last_ms: int | None = field(default=None, init=False, repr=False)
  _last_score: float | None = field(default=None, init=False, repr=False)

  def reset(self) -> None:
    self._last_frame_id = None
    self._last_ms = None
    self._last_score = None

  def should_skip(
    self,
    *,
    frame_id: int,
    elapsed_ms: int,
    match_score: float | None,
    force: bool = False,
  ) -> bool:
    if force:
      return False
    if self._last_frame_id is not None and frame_id == self._last_frame_id:
      return True
    if self._last_ms is not None:
      gap = elapsed_ms - self._last_ms
      if gap < self.min_frame_gap_ms:
        if match_score is not None and self._last_score is not None:
          if abs(match_score - self._last_score) < self.score_similarity_threshold:
            return True
        elif gap < self.min_frame_gap_ms // 2:
          return True
    return False

  def record(self, *, frame_id: int, elapsed_ms: int, match_score: float | None) -> None:
    self._last_frame_id = frame_id
    self._last_ms = elapsed_ms
    self._last_score = match_score