"""Crop a face region from a BGR frame using a normalized bounding box."""

from __future__ import annotations

import numpy as np

from src.ai.detection_result import BoundingBox


class EmptyCropError(ValueError):
    """Raised when the computed crop has zero area."""


def crop_face(
    frame: np.ndarray,
    box: BoundingBox,
    *,
    padding: float = 0.15,
) -> np.ndarray:
    """Return a BGR crop for ``box`` with fractional ``padding``, clamped to the frame."""
    if frame.size == 0:
        raise EmptyCropError("Frame is empty")

    height, width = frame.shape[:2]
    x1, y1, x2, y2 = box.to_pixel(width, height)

    pad_x = int((x2 - x1) * padding)
    pad_y = int((y2 - y1) * padding)

    x1 = max(0, x1 - pad_x)
    y1 = max(0, y1 - pad_y)
    x2 = min(width, x2 + pad_x)
    y2 = min(height, y2 + pad_y)

    if x2 <= x1 or y2 <= y1:
        raise EmptyCropError("Crop bounds are empty after clamping")

    crop = frame[y1:y2, x1:x2]
    if crop.size == 0:
        raise EmptyCropError("Crop region has zero pixels")

    return crop.copy()
