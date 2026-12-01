"""Consent-gated reaction image capture for a gameplay session."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

import numpy as np

from src.ai.detection_result import BoundingBox, DetectionResult
from src.capture import face_cropper
from src.capture.continuous_capture import ContinuousCaptureController
from src.capture.image_storage import (
    delete_session_directory,
    safe_capture_filename,
    save_jpeg_atomic,
)
from src.capture.moment_selector import MomentSelector
from src.capture.reaction_moment import CaptureMomentRecord, ReactionMoment
from src.core.enums import ExpressionLabel, RoundResultStatus


@dataclass
class _TrackedFrame:
    match_score: float
    frame: np.ndarray
    bounding_box: BoundingBox


@dataclass
class CaptureManager:
    """Tracks the best in-round frame and saves crops when consent is granted."""

    session_id: UUID
    capture_root: Path
    consent: bool = False
    padding: float = 0.15
    player_id: UUID | None = None
    continuous: ContinuousCaptureController | None = None

    _best: _TrackedFrame | None = field(default=None, init=False, repr=False)
    _last_frame: np.ndarray | None = field(default=None, init=False, repr=False)
    _active_round: int | None = field(default=None, init=False, repr=False)
    _active_expression: ExpressionLabel | None = field(default=None, init=False, repr=False)
    _last_round_moments: tuple[ReactionMoment, ...] = field(
        default=(), init=False, repr=False
    )
    _last_result_status: RoundResultStatus = field(
        default=RoundResultStatus.TIMEOUT, init=False, repr=False
    )

    @classmethod
    def from_settings(
        cls,
        *,
        session_id: UUID,
        player_id: UUID,
        capture_root: Path,
        consent: bool,
        settings: object | None,
    ) -> CaptureManager:
        padding = float(getattr(settings, "capture_face_padding", 0.25)) if settings else 0.25
        continuous: ContinuousCaptureController | None = None
        enabled = bool(
            getattr(settings, "enable_continuous_reaction_capture", False)
        ) if settings else False
        if enabled:
            continuous = ContinuousCaptureController(
                session_id=session_id,
                player_id=player_id,
                capture_root=capture_root,
                consent=consent,
                interval_ms=int(getattr(settings, "capture_interval_ms", 450)),
                max_per_round=int(
                    getattr(settings, "max_captures_per_round_per_player", 12)
                ),
                capture_failed_attempts=bool(
                    getattr(settings, "capture_failed_attempts", True)
                ),
                padding=padding,
                jpeg_quality=int(getattr(settings, "capture_quality", 85)),
                min_frame_gap_ms=int(
                    getattr(settings, "capture_min_frame_gap_ms", 100)
                ),
                score_similarity_threshold=float(
                    getattr(settings, "capture_score_similarity_threshold", 0.02)
                ),
            )
        return cls(
            session_id=session_id,
            capture_root=capture_root,
            consent=consent,
            padding=padding,
            player_id=player_id,
            continuous=continuous,
        )

    @property
    def session_dir(self) -> Path:
        return self.capture_root / f"session_{self.session_id}"

    def set_consent(self, consent: bool) -> None:
        self.consent = consent
        if self.continuous is not None:
            self.continuous.set_consent(consent)

    def begin_round(self, round_number: int, target: ExpressionLabel) -> None:
        self._best = None
        self._last_frame = None
        self._active_round = round_number
        self._active_expression = target
        self._last_round_moments = ()
        if self.continuous is not None:
            self.continuous.begin_round(round_number, target)

    def observe_detection(
        self,
        result: DetectionResult,
        clean_frame: np.ndarray | None,
    ) -> None:
        """Update the best-frame buffer while a round is active."""
        if clean_frame is None or self._active_round is None:
            return

        # Keep a recent frame so timeout/fail can still save something with consent.
        self._last_frame = clean_frame.copy()

        if not result.face_detected or result.bounding_box is None:
            return

        if self.continuous is not None:
            # Always use monotonic time — DetectionResult.timestamp is wall clock.
            self.continuous.observe(result, clean_frame, now=time.monotonic())

        if self._best is None or result.match_score > self._best.match_score:
            self._best = _TrackedFrame(
                match_score=result.match_score,
                frame=clean_frame.copy(),
                bounding_box=result.bounding_box,
            )

    def capture_success(
        self,
        round_number: int,
        target: ExpressionLabel,
        *,
        clean_frame: np.ndarray | None = None,
        bounding_box: BoundingBox | None = None,
        match_score: float | None = None,
    ) -> Path | None:
        self._last_result_status = RoundResultStatus.CORRECT
        if self.continuous is not None:
            self.continuous.mark_success(
                frame=clean_frame,
                box=bounding_box,
                match_score=match_score,
            )
            self._last_round_moments = self.continuous.moments()
            rep = MomentSelector.representative_path(
                self._last_round_moments,
                result_status=RoundResultStatus.CORRECT,
            )
            if rep is not None:
                return rep
        return self._save_round(
            round_number,
            target,
            clean_frame=clean_frame,
            bounding_box=bounding_box,
        )

    def capture_timeout(
        self,
        round_number: int,
        target: ExpressionLabel,
    ) -> Path | None:
        self._last_result_status = RoundResultStatus.TIMEOUT
        if self.continuous is not None:
            frame = None
            box = None
            score = None
            if self._best is not None and self._active_round == round_number:
                frame = self._best.frame
                box = self._best.bounding_box
                score = self._best.match_score
            elif self._last_frame is not None:
                frame = self._last_frame
            self.continuous.mark_timeout(
                frame=frame,
                box=box,
                match_score=score,
            )
            self._last_round_moments = self.continuous.moments()
            rep = MomentSelector.representative_path(
                self._last_round_moments,
                result_status=RoundResultStatus.TIMEOUT,
            )
            if rep is not None:
                return rep
        if self._best is not None and self._active_round == round_number:
            return self._save_round(
                round_number,
                target,
                clean_frame=self._best.frame,
                bounding_box=self._best.bounding_box,
            )
        return self._save_round(round_number, target)

    def capture_failure(
        self,
        round_number: int,
        target: ExpressionLabel,
    ) -> Path | None:
        """Save a consented still for an incorrect / failed round."""
        self._last_result_status = RoundResultStatus.TIMEOUT
        if self.continuous is not None:
            frame = None
            box = None
            score = None
            if self._best is not None and self._active_round == round_number:
                frame = self._best.frame
                box = self._best.bounding_box
                score = self._best.match_score
            elif self._last_frame is not None:
                frame = self._last_frame
            self.continuous.mark_failure(
                frame=frame,
                box=box,
                match_score=score,
            )
            self._last_round_moments = self.continuous.moments()
            rep = MomentSelector.representative_path(
                self._last_round_moments,
                result_status=RoundResultStatus.TIMEOUT,
            )
            if rep is not None:
                return rep
        if self._best is not None and self._active_round == round_number:
            return self._save_round(
                round_number,
                target,
                clean_frame=self._best.frame,
                bounding_box=self._best.bounding_box,
            )
        return self._save_round(round_number, target)

    def round_moment_records(self) -> tuple[CaptureMomentRecord, ...]:
        if self.continuous is None:
            return ()
        return tuple(
            CaptureMomentRecord.from_moment(m) for m in self._last_round_moments
        )

    def close(self) -> None:
        if self.continuous is not None:
            self.continuous.close()

    def delete_session_captures(self) -> None:
        delete_session_directory(self.session_dir, root=self.capture_root.resolve())

    def _save_round(
        self,
        round_number: int,
        target: ExpressionLabel,
        *,
        clean_frame: np.ndarray | None = None,
        bounding_box: BoundingBox | None = None,
    ) -> Path | None:
        if not self.consent:
            return None

        frame = clean_frame
        box = bounding_box
        if frame is None and self._best is not None and self._best.frame is not None:
            frame = self._best.frame
            box = box or self._best.bounding_box
        if frame is None and self._last_frame is not None:
            frame = self._last_frame
        if frame is None:
            return None

        try:
            if box is not None:
                crop = face_cropper.crop_face(frame, box, padding=self.padding)
            else:
                # Consent-gated fallback: center still when face box was never locked.
                crop = _center_crop(frame, padding=self.padding)
        except face_cropper.EmptyCropError:
            return None

        filename = safe_capture_filename(round_number, target)
        dest = self.session_dir / filename
        save_jpeg_atomic(dest, crop)
        return dest


def _center_crop(frame: np.ndarray, *, padding: float = 0.25) -> np.ndarray:
    if frame.size == 0:
        raise face_cropper.EmptyCropError("Frame is empty")
    height, width = frame.shape[:2]
    side = int(min(height, width) * (1.0 - min(0.5, max(0.0, padding))))
    side = max(32, side)
    x1 = max(0, (width - side) // 2)
    y1 = max(0, (height - side) // 2)
    x2 = min(width, x1 + side)
    y2 = min(height, y1 + side)
    crop = frame[y1:y2, x1:x2]
    if crop.size == 0:
        raise face_cropper.EmptyCropError("Center crop empty")
    return crop