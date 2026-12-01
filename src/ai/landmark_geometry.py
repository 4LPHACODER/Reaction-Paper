"""Geometric proxies from MediaPipe Face Mesh landmarks (optional enrichment)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

# Common Face Mesh indices (478-point topology).
_LEFT_EYE_OUTER = 33
_RIGHT_EYE_OUTER = 263
_LEFT_MOUTH_CORNER = 61
_RIGHT_MOUTH_CORNER = 291
_UPPER_LIP = 13
_LOWER_LIP = 14
_LEFT_INNER_BROW = 107
_RIGHT_INNER_BROW = 336
_NOSE_TIP = 1


@dataclass(frozen=True)
class GeometryFeatures:
    """Normalized geometry hints in roughly 0..1."""

    interocular_distance: float = 0.0
    mouth_corner_drop: float = 0.0
    mouth_open_ratio: float = 0.0
    brow_inner_raise: float = 0.0

    @property
    def available(self) -> bool:
        return self.interocular_distance > 1e-6


def _point_xy(landmarks: Sequence[Any], index: int) -> tuple[float, float] | None:
    if index < 0 or index >= len(landmarks):
        return None
    item = landmarks[index]
    if isinstance(item, Mapping):
        try:
            return float(item["x"]), float(item["y"])
        except (KeyError, TypeError, ValueError):
            return None
    try:
        return float(getattr(item, "x", 0.0)), float(getattr(item, "y", 0.0))
    except (TypeError, ValueError):
        return None


def _dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def interocular_distance(landmarks: Sequence[Any] | np.ndarray | None) -> float:
    """Eye-corner separation, normalized by face width proxy."""
    if landmarks is None:
        return 0.0
    seq: Sequence[Any] = landmarks  # type: ignore[assignment]
    left = _point_xy(seq, _LEFT_EYE_OUTER)
    right = _point_xy(seq, _RIGHT_EYE_OUTER)
    if left is None or right is None:
        return 0.0
    raw = _dist(left, right)
    return _clamp01(raw * 2.5)


def mouth_corner_drop(landmarks: Sequence[Any] | np.ndarray | None) -> float:
    """Corner droop vs upper lip (higher = more frown-like geometry)."""
    if landmarks is None:
        return 0.0
    seq: Sequence[Any] = landmarks  # type: ignore[assignment]
    upper = _point_xy(seq, _UPPER_LIP)
    left = _point_xy(seq, _LEFT_MOUTH_CORNER)
    right = _point_xy(seq, _RIGHT_MOUTH_CORNER)
    if upper is None or left is None or right is None:
        return 0.0
    # Image y grows downward; droop when corners below upper lip.
    drop_left = max(0.0, left[1] - upper[1])
    drop_right = max(0.0, right[1] - upper[1])
    mean_drop = (drop_left + drop_right) * 0.5
    return _clamp01(mean_drop * 12.0)


def mouth_open_ratio(landmarks: Sequence[Any] | np.ndarray | None) -> float:
    """Vertical lip gap relative to interocular distance."""
    if landmarks is None:
        return 0.0
    seq: Sequence[Any] = landmarks  # type: ignore[assignment]
    upper = _point_xy(seq, _UPPER_LIP)
    lower = _point_xy(seq, _LOWER_LIP)
    left_eye = _point_xy(seq, _LEFT_EYE_OUTER)
    right_eye = _point_xy(seq, _RIGHT_EYE_OUTER)
    if upper is None or lower is None or left_eye is None or right_eye is None:
        return 0.0
    iod = _dist(left_eye, right_eye)
    if iod <= 1e-6:
        return 0.0
    gap = max(0.0, lower[1] - upper[1])
    return _clamp01(gap / iod)


def brow_inner_raise(landmarks: Sequence[Any] | np.ndarray | None) -> float:
    """Inner brow lift vs eye line (sad brow proxy)."""
    if landmarks is None:
        return 0.0
    seq: Sequence[Any] = landmarks  # type: ignore[assignment]
    left_brow = _point_xy(seq, _LEFT_INNER_BROW)
    right_brow = _point_xy(seq, _RIGHT_INNER_BROW)
    left_eye = _point_xy(seq, _LEFT_EYE_OUTER)
    right_eye = _point_xy(seq, _RIGHT_EYE_OUTER)
    if None in (left_brow, right_brow, left_eye, right_eye):
        return 0.0
    assert left_brow and right_brow and left_eye and right_eye
    eye_y = (left_eye[1] + right_eye[1]) * 0.5
    brow_y = (left_brow[1] + right_brow[1]) * 0.5
    # Raised brow sits above eye (smaller y).
    raise_amount = max(0.0, eye_y - brow_y)
    return _clamp01(raise_amount * 10.0)


def extract_geometry_features(
    landmarks: Sequence[Any] | np.ndarray | None,
) -> GeometryFeatures:
    """Compute all geometry proxies; safe defaults when landmarks are missing."""
    return GeometryFeatures(
        interocular_distance=interocular_distance(landmarks),
        mouth_corner_drop=mouth_corner_drop(landmarks),
        mouth_open_ratio=mouth_open_ratio(landmarks),
        brow_inner_raise=brow_inner_raise(landmarks),
    )