"""Consent-gated per-player test and competitive round captures for multiplayer sessions."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

import numpy as np

from src.ai.detection_result import BoundingBox
from src.ai.track_association import bbox_iou
from src.capture import face_cropper
from src.capture.image_storage import save_jpeg_atomic
from src.core.enums import ExpressionLabel
from src.core.exceptions import ReactionPaperError
from src.multiplayer.multiplayer_config import MultiplayerConfig

RoundCaptureOutcome = Literal["success", "failed", "timeout"]

_PROVISIONAL_DIR = "provisional"


class MultiplayerCaptureError(ReactionPaperError):
    """Raised when a multiplayer capture cannot be performed."""


def round_capture_filename(round_number: int, expression: ExpressionLabel) -> str:
    """Filesystem-safe competitive capture name (no player identifiers)."""
    return f"round_{round_number:03d}_{expression.value}.jpg"


@dataclass
class MultiplayerCapture:
    """Save face crops for authorized players during detection and competitive play."""

    session_id: UUID
    config: MultiplayerConfig

    @property
    def session_dir(self) -> Path:
        return self.config.multiplayer_capture_dir / f"session_{self.session_id}"

    def player_dir(self, slot_number: int) -> Path:
        return self.session_dir / f"player_{slot_number:03d}"

    def capture_test(
        self,
        *,
        slot_number: int,
        frame: np.ndarray,
        bounding_box: BoundingBox,
        track_id: UUID,
        assigned_track_id: UUID | None,
        capture_consent: bool,
        other_boxes: tuple[BoundingBox, ...] = (),
        overlap_threshold: float | None = None,
    ) -> Path | None:
        if self.config.require_individual_capture_consent and not capture_consent:
            return None
        if assigned_track_id is None or assigned_track_id != track_id:
            raise MultiplayerCaptureError("Track does not match assigned player")
        threshold = (
            overlap_threshold
            if overlap_threshold is not None
            else self.config.player_ready_max_face_overlap
        )
        for other in other_boxes:
            if bbox_iou(bounding_box, other) > threshold:
                raise MultiplayerCaptureError("Crop overlaps another player face")

        try:
            crop = face_cropper.crop_face(
                frame,
                bounding_box,
                padding=self.config.capture_face_padding,
            )
        except face_cropper.EmptyCropError as exc:
            raise MultiplayerCaptureError("Unable to crop face region") from exc

        dest = self.player_dir(slot_number) / f"test_capture_{uuid4()}.jpg"
        return save_jpeg_atomic(dest, crop, quality=self.config.capture_quality)

    def capture_round_reaction(
        self,
        *,
        slot_number: int,
        round_number: int,
        target_expression: ExpressionLabel,
        outcome: RoundCaptureOutcome,
        frame: np.ndarray,
        bounding_box: BoundingBox,
        track_id: UUID,
        assigned_track_id: UUID | None,
        capture_consent: bool,
        other_boxes: tuple[BoundingBox, ...] = (),
        overlap_threshold: float | None = None,
        provisional: bool = False,
        tracking_unambiguous: bool = True,
    ) -> Path | None:
        """Persist a face crop for a competitive round outcome when policy allows."""
        if not self.config.enable_reaction_capture:
            return None
        if not tracking_unambiguous:
            raise MultiplayerCaptureError("Tracking is ambiguous")
        if outcome == "success" and not self.config.capture_correct_reactions:
            return None
        if outcome == "failed" and not self.config.capture_failed_reactions:
            return None
        if outcome == "timeout" and not self.config.capture_timeout_reactions:
            return None
        if self.config.require_individual_capture_consent and not capture_consent:
            return None
        if assigned_track_id is None or assigned_track_id != track_id:
            raise MultiplayerCaptureError("Track does not match assigned player")
        threshold = (
            overlap_threshold
            if overlap_threshold is not None
            else self.config.player_ready_max_face_overlap
        )
        for other in other_boxes:
            if bbox_iou(bounding_box, other) > threshold:
                raise MultiplayerCaptureError("Crop overlaps another player face")

        try:
            crop = face_cropper.crop_face(
                frame,
                bounding_box,
                padding=self.config.capture_face_padding,
            )
        except face_cropper.EmptyCropError as exc:
            raise MultiplayerCaptureError("Unable to crop face region") from exc

        name = round_capture_filename(round_number, target_expression)
        if provisional:
            dest = self.player_dir(slot_number) / _PROVISIONAL_DIR / name
        else:
            dest = self.player_dir(slot_number) / name
        return save_jpeg_atomic(dest, crop, quality=self.config.capture_quality)

    def commit_round_captures(
        self,
        *,
        round_number: int,
        target_expression: ExpressionLabel,
        slot_numbers: tuple[int, ...],
    ) -> list[Path]:
        """Promote provisional crops to committed paths for a completed round."""
        name = round_capture_filename(round_number, target_expression)
        promoted: list[Path] = []
        for slot in slot_numbers:
            player = self.player_dir(slot)
            provisional = player / _PROVISIONAL_DIR / name
            final = player / name
            if not provisional.is_file():
                continue
            final.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(provisional), str(final))
            promoted.append(final)
        return promoted

    def cleanup_provisional_captures(
        self,
        *,
        round_number: int,
        target_expression: ExpressionLabel,
        slot_numbers: tuple[int, ...] | None = None,
    ) -> None:
        """Remove provisional captures when a round is invalidated."""
        name = round_capture_filename(round_number, target_expression)
        if slot_numbers is None:
            if not self.session_dir.is_dir():
                return
            player_dirs = [p for p in self.session_dir.glob("player_*") if p.is_dir()]
            slots = [int(p.name.removeprefix("player_")) for p in player_dirs]
        else:
            slots = list(slot_numbers)
        for slot in slots:
            provisional = self.player_dir(slot) / _PROVISIONAL_DIR / name
            provisional.unlink(missing_ok=True)
            prov_dir = self.player_dir(slot) / _PROVISIONAL_DIR
            if prov_dir.is_dir() and not any(prov_dir.iterdir()):
                prov_dir.rmdir()

    def capture_path_for_round(
        self,
        *,
        slot_number: int,
        round_number: int,
        target_expression: ExpressionLabel,
    ) -> Path:
        """Resolved committed capture path (may not exist)."""
        return self.player_dir(slot_number) / round_capture_filename(
            round_number, target_expression
        )
