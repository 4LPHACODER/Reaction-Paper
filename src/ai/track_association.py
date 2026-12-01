"""Spatial association helpers for multi-face tracking."""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import permutations

from src.ai.detection_result import BoundingBox

_INFINITE_COST = 1e9


def bbox_center(box: BoundingBox) -> tuple[float, float]:
    return ((box.x_min + box.x_max) / 2.0, (box.y_min + box.y_max) / 2.0)


def _bbox_area(box: BoundingBox) -> float:
    width = max(0.0, box.x_max - box.x_min)
    height = max(0.0, box.y_max - box.y_min)
    return width * height


def bbox_iou(a: BoundingBox | None, b: BoundingBox | None) -> float:
    """Intersection over union for axis-aligned boxes in normalized coordinates."""
    if a is None or b is None:
        return 0.0
    inter_w = max(0.0, min(a.x_max, b.x_max) - max(a.x_min, b.x_min))
    inter_h = max(0.0, min(a.y_max, b.y_max) - max(a.y_min, b.y_min))
    intersection = inter_w * inter_h
    if intersection <= 0.0:
        return 0.0
    union = _bbox_area(a) + _bbox_area(b) - intersection
    if union <= 0.0:
        return 0.0
    return max(0.0, min(1.0, intersection / union))


def center_distance(
    a: BoundingBox | None,
    b: BoundingBox | None,
    *,
    a_center: tuple[float, float] | None = None,
    b_center: tuple[float, float] | None = None,
) -> float:
    """Normalized Euclidean distance between bounding box centers."""
    if a_center is None:
        if a is None:
            return 1.0
        a_center = bbox_center(a)
    if b_center is None:
        if b is None:
            return 1.0
        b_center = bbox_center(b)
    dx = a_center[0] - b_center[0]
    dy = a_center[1] - b_center[1]
    return math.sqrt(dx * dx + dy * dy)


def association_cost(
    previous: BoundingBox | None,
    current: BoundingBox | None,
    *,
    iou_weight: float = 0.60,
    distance_weight: float = 0.40,
    max_center_distance: float | None = None,
    min_iou: float | None = None,
) -> float:
    """Combined association cost; lower is a better spatial match."""
    iou = bbox_iou(previous, current)
    dist = center_distance(previous, current)
    if max_center_distance is not None and dist > max_center_distance:
        return _INFINITE_COST
    if min_iou is not None and iou < min_iou:
        return _INFINITE_COST
    weight_sum = iou_weight + distance_weight
    if weight_sum <= 0.0:
        return _INFINITE_COST
    return (iou_weight / weight_sum) * (1.0 - iou) + (distance_weight / weight_sum) * dist


@dataclass(frozen=True)
class AssignmentResult:
    """One-to-one track-to-observation assignment."""

    pairs: tuple[tuple[int, int], ...]
    total_cost: float
    is_ambiguous: bool


def assign_one_to_one(
    cost_matrix: list[list[float]],
    *,
    ambiguity_margin: float = 0.10,
) -> AssignmentResult:
    """Exhaustive minimum-cost one-to-one assignment for small N (<=4)."""
    n_tracks = len(cost_matrix)
    if n_tracks == 0:
        return AssignmentResult(pairs=(), total_cost=0.0, is_ambiguous=False)
    n_obs = len(cost_matrix[0]) if cost_matrix else 0
    if n_obs == 0:
        return AssignmentResult(pairs=(), total_cost=0.0, is_ambiguous=False)

    candidates: list[tuple[float, tuple[tuple[int, int], ...]]] = []

    if n_tracks <= n_obs:
        for perm in permutations(range(n_obs), n_tracks):
            pairs = tuple((i, perm[i]) for i in range(n_tracks))
            total = sum(cost_matrix[i][j] for i, j in pairs)
            if any(cost_matrix[i][j] >= _INFINITE_COST for i, j in pairs):
                continue
            candidates.append((total, pairs))
    else:
        for perm in permutations(range(n_tracks), n_obs):
            pairs = tuple((perm[j], j) for j in range(n_obs))
            total = sum(cost_matrix[i][j] for i, j in pairs)
            if any(cost_matrix[i][j] >= _INFINITE_COST for i, j in pairs):
                continue
            candidates.append((total, pairs))

    if not candidates:
        return AssignmentResult(pairs=(), total_cost=_INFINITE_COST, is_ambiguous=False)

    candidates.sort(key=lambda item: item[0])
    best_cost, best_pairs = candidates[0]
    is_ambiguous = False
    if len(candidates) > 1:
        second_cost = candidates[1][0]
        if abs(second_cost - best_cost) <= ambiguity_margin:
            is_ambiguous = True
    return AssignmentResult(pairs=best_pairs, total_cost=best_cost, is_ambiguous=is_ambiguous)
