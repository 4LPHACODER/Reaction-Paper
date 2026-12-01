"""Frame conversion and overlay rendering helpers."""

from __future__ import annotations

import cv2
import numpy as np

from src.ai.detection_result import BoundingBox, DetectionResult
from src.core.constants import (
    OVERLAY_COLOR_CORRECT,
    OVERLAY_COLOR_INACTIVE,
    OVERLAY_COLOR_INCORRECT,
    OVERLAY_COLOR_WARNING,
)
from src.core.enums import ValidationStatus
from src.core.exceptions import FrameProcessingError
from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult
from src.ui.components.multi_face_overlay import draw_multiplayer_overlays


def bgr_to_rgb(frame_bgr: np.ndarray) -> np.ndarray:
    if frame_bgr is None or frame_bgr.size == 0:
        raise FrameProcessingError("Cannot convert empty frame")
    return cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)


def _status_color(status: ValidationStatus) -> tuple[int, int, int]:
    if status == ValidationStatus.CORRECT:
        return OVERLAY_COLOR_CORRECT
    if status in {ValidationStatus.INCORRECT}:
        return OVERLAY_COLOR_INCORRECT
    if status in {
        ValidationStatus.INSUFFICIENT_SCORE,
        ValidationStatus.HOLDING,
        ValidationStatus.AMBIGUOUS,
        ValidationStatus.UNSTABLE,
    }:
        return OVERLAY_COLOR_WARNING
    return OVERLAY_COLOR_INACTIVE


def _draw_corner_brackets(
    frame: np.ndarray,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    color: tuple[int, int, int],
    *,
    thickness: int = 2,
    arm: int | None = None,
) -> None:
    """Draw L-shaped corner brackets instead of a thick full box."""
    width = max(1, x2 - x1)
    height = max(1, y2 - y1)
    length = arm if arm is not None else max(12, min(width, height) // 5)
    # Top-left
    cv2.line(frame, (x1, y1), (x1 + length, y1), color, thickness, cv2.LINE_AA)
    cv2.line(frame, (x1, y1), (x1, y1 + length), color, thickness, cv2.LINE_AA)
    # Top-right
    cv2.line(frame, (x2, y1), (x2 - length, y1), color, thickness, cv2.LINE_AA)
    cv2.line(frame, (x2, y1), (x2, y1 + length), color, thickness, cv2.LINE_AA)
    # Bottom-left
    cv2.line(frame, (x1, y2), (x1 + length, y2), color, thickness, cv2.LINE_AA)
    cv2.line(frame, (x1, y2), (x1, y2 - length), color, thickness, cv2.LINE_AA)
    # Bottom-right
    cv2.line(frame, (x2, y2), (x2 - length, y2), color, thickness, cv2.LINE_AA)
    cv2.line(frame, (x2, y2), (x2, y2 - length), color, thickness, cv2.LINE_AA)


def draw_overlays(
    frame_bgr: np.ndarray,
    result: DetectionResult,
    *,
    draw_landmarks: bool = True,
    draw_bounding_box: bool = True,
    show_score: bool = True,
    show_fps: bool = True,
    show_debug_labels: bool = True,
    mirrored: bool = True,
) -> np.ndarray:
    """Draw detection overlays onto a BGR frame.

    Coordinates from MediaPipe are normalized in the same space as the frame
    passed to inference. Because mirroring happens before inference when enabled,
    landmark/bbox coordinates already match the mirrored preview.
    """
    if frame_bgr is None or frame_bgr.size == 0:
        raise FrameProcessingError("Cannot draw overlays on empty frame")

    output = frame_bgr.copy()
    height, width = output.shape[:2]
    color = _status_color(result.validation_status)

    if draw_bounding_box and result.bounding_box is not None:
        x1, y1, x2, y2 = result.bounding_box.to_pixel(width, height)
        _draw_corner_brackets(output, x1, y1, x2, y2, color)

    if draw_landmarks and result.landmarks:
        step = max(1, len(result.landmarks) // 120)
        for landmark in result.landmarks[::step]:
            x = int(landmark.x * width)
            y = int(landmark.y * height)
            if mirrored:
                # Frame is already mirrored before detection; keep coordinates as-is.
                pass
            cv2.circle(output, (x, y), 1, color, -1)

    if show_debug_labels:
        label = result.detected_expression.value.upper()
        target = result.target_expression.value.upper() if result.target_expression else "-"
        lines = [
            f"Detected: {label}",
            f"Target: {target}",
            f"Validation: {result.validation_status.value.upper()}",
        ]
        if show_score:
            lines.append(f"Match: {result.match_score * 100:.0f}%")
        if show_fps:
            lines.append(f"FPS: {result.processing_fps:.1f}")
            lines.append(f"AI: {result.inference_time_ms:.1f} ms")

        y = 28
        for line in lines:
            cv2.putText(
                output,
                line,
                (16, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                color,
                2,
                cv2.LINE_AA,
            )
            y += 26

    if result.hold_progress > 0:
        bar_w = int((width - 32) * result.hold_progress)
        # Track matches dark surface secondary (#1B2030 → BGR).
        cv2.rectangle(output, (16, height - 28), (width - 16, height - 12), (48, 32, 27), -1)
        cv2.rectangle(output, (16, height - 28), (16 + bar_w, height - 12), color, -1)

    return output


class FrameProcessor:
    """Utility facade for common frame transforms."""

    @staticmethod
    def to_rgb(frame_bgr: np.ndarray) -> np.ndarray:
        return bgr_to_rgb(frame_bgr)

    @staticmethod
    def annotate(
        frame_bgr: np.ndarray,
        result: DetectionResult,
        *,
        draw_landmarks: bool,
        draw_bounding_box: bool,
        show_score: bool,
        show_fps: bool,
        mirrored: bool,
        show_debug_labels: bool = True,
    ) -> np.ndarray:
        return draw_overlays(
            frame_bgr,
            result,
            draw_landmarks=draw_landmarks,
            draw_bounding_box=draw_bounding_box,
            show_score=show_score,
            show_fps=show_fps,
            show_debug_labels=show_debug_labels,
            mirrored=mirrored,
        )

    @staticmethod
    def annotate_multiplayer(
        frame_bgr: np.ndarray,
        result: MultiplayerDetectionResult,
        *,
        slot_colors: dict[int, str] | None = None,
        unassigned_boxes: tuple[BoundingBox, ...] = (),
        draw_bounding_box: bool = True,
        show_score: bool = True,
        show_fps: bool = True,
    ) -> np.ndarray:
        return draw_multiplayer_overlays(
            frame_bgr,
            result,
            slot_colors=slot_colors,
            unassigned_boxes=unassigned_boxes,
            draw_bounding_box=draw_bounding_box,
            show_score=show_score,
            show_fps=show_fps,
        )
