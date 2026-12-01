"""Draw per-player overlays on multiplayer preview frames."""

from __future__ import annotations

import cv2
import numpy as np

from src.ai.detection_result import BoundingBox
from src.core.constants import OVERLAY_COLOR_INACTIVE
from src.core.exceptions import FrameProcessingError
from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult
from src.multiplayer.player_detection_result import PlayerDetectionResult


def hex_to_bgr(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return OVERLAY_COLOR_INACTIVE
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return (b, g, r)


def draw_multiplayer_overlays(
    frame_bgr: np.ndarray,
    result: MultiplayerDetectionResult,
    *,
    slot_colors: dict[int, str] | None = None,
    unassigned_boxes: tuple[BoundingBox, ...] = (),
    draw_bounding_box: bool = True,
    show_score: bool = True,
    show_fps: bool = True,
) -> np.ndarray:
    """Draw colored boxes and labels for each player plus gray unassigned faces."""
    if frame_bgr is None or frame_bgr.size == 0:
        raise FrameProcessingError("Cannot draw multiplayer overlays on empty frame")

    output = frame_bgr.copy()
    height, width = output.shape[:2]
    colors = slot_colors or {}

    for player in result.player_results:
        if not draw_bounding_box or player.bounding_box is None:
            continue
        color = hex_to_bgr(colors.get(player.slot_number, "#888888"))
        _draw_player_box(output, player, color, width, height, show_score)

    gray = OVERLAY_COLOR_INACTIVE
    for box in unassigned_boxes:
        x1, y1, x2, y2 = box.to_pixel(width, height)
        cv2.rectangle(output, (x1, y1), (x2, y2), gray, 2)
        cv2.putText(
            output,
            "Unassigned",
            (x1, max(20, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            gray,
            2,
            cv2.LINE_AA,
        )

    if show_fps and result.processing_fps > 0:
        cv2.putText(
            output,
            f"FPS: {result.processing_fps:.1f}  AI: {result.inference_time_ms:.1f} ms",
            (16, height - 16),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (200, 200, 200),
            1,
            cv2.LINE_AA,
        )

    if result.tracking_warning:
        cv2.putText(
            output,
            result.tracking_warning,
            (16, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 165, 255),
            2,
            cv2.LINE_AA,
        )

    return output


def _draw_player_box(
    output: np.ndarray,
    player: PlayerDetectionResult,
    color: tuple[int, int, int],
    width: int,
    height: int,
    show_score: bool,
) -> None:
    assert player.bounding_box is not None
    x1, y1, x2, y2 = player.bounding_box.to_pixel(width, height)
    cv2.rectangle(output, (x1, y1), (x2, y2), color, 2)
    target = player.target_expression.value.upper() if player.target_expression else "-"
    detected = player.detected_expression.value.upper()
    lines = [
        f"{player.player_name} (#{player.slot_number})",
        f"{detected} → {target}",
        f"Track: {player.tracking_state.value}",
    ]
    if show_score:
        lines.append(f"Match: {player.match_score * 100:.0f}%")
    if player.is_ready:
        lines.append("READY")
    y = max(20, y1 - 8)
    for line in reversed(lines):
        y -= 18
        cv2.putText(
            output,
            line,
            (x1, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            1,
            cv2.LINE_AA,
        )
