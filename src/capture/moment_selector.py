"""Choose representative reaction images for PDFs and legacy fields."""

from __future__ import annotations

from pathlib import Path

from src.capture.reaction_moment import CaptureMomentRecord, CaptureReason, ReactionMoment
from src.core.enums import RoundResultStatus


def _existing(path: Path | None) -> Path | None:
  if path is None:
    return None
  return path if path.is_file() else None


class MomentSelector:
  """Pick images from real captures only — never fabricate placeholders."""

  @staticmethod
  def representative_path(
    moments: tuple[ReactionMoment, ...] | tuple[CaptureMomentRecord, ...],
    *,
    result_status: RoundResultStatus,
  ) -> Path | None:
    """Backward-compatible single image for ``RoundResult.capture_path``."""
    ranked = MomentSelector.best_moments(moments, result_status=result_status, limit=1)
    if ranked:
      return _existing(ranked[0].path)
    for moment in moments:
      path = _existing(getattr(moment, "path", None))
      if path is not None:
        return path
    return None

  @staticmethod
  def best_moments(
    moments: tuple[ReactionMoment, ...] | tuple[CaptureMomentRecord, ...],
    *,
    result_status: RoundResultStatus,
    limit: int = 4,
  ) -> tuple[ReactionMoment | CaptureMomentRecord, ...]:
    if not moments:
      return ()

    prefer: list[CaptureReason] = []
    if result_status == RoundResultStatus.CORRECT:
      prefer = [
        CaptureReason.SUCCESS,
        CaptureReason.PEAK_EXPRESSION,
        CaptureReason.FIRST_ATTEMPT,
      ]
    else:
      prefer = [
        CaptureReason.TIMEOUT,
        CaptureReason.FAILURE,
        CaptureReason.PEAK_EXPRESSION,
        CaptureReason.PERIODIC,
      ]

    chosen: list[ReactionMoment | CaptureMomentRecord] = []
    seen_paths: set[str] = set()

    def reason_of(m: ReactionMoment | CaptureMomentRecord) -> CaptureReason:
      raw = m.reason if isinstance(m.reason, CaptureReason) else CaptureReason(m.reason)
      return raw

    for want in prefer:
      for moment in moments:
        if reason_of(moment) != want:
          continue
        path = _existing(moment.path)
        if path is None:
          continue
        key = str(path)
        if key in seen_paths:
          continue
        seen_paths.add(key)
        chosen.append(moment)
        if len(chosen) >= limit:
          return tuple(chosen)

    for moment in sorted(
      moments,
      key=lambda m: (m.match_score is None, -(m.match_score or 0.0)),
    ):
      path = _existing(moment.path)
      if path is None:
        continue
      key = str(path)
      if key in seen_paths:
        continue
      seen_paths.add(key)
      chosen.append(moment)
      if len(chosen) >= limit:
        break
    return tuple(chosen)

  @staticmethod
  def chronological_with_files(
    moments: tuple[ReactionMoment, ...] | tuple[CaptureMomentRecord, ...],
  ) -> tuple[ReactionMoment | CaptureMomentRecord, ...]:
    items = [m for m in moments if _existing(m.path) is not None]
    return tuple(sorted(items, key=lambda m: (m.captured_at, m.frame_id)))