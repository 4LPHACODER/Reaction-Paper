"""Unit tests for spatial track association helpers."""

from __future__ import annotations

from src.ai.detection_result import BoundingBox
from src.ai.track_association import (
    assign_one_to_one,
    association_cost,
    bbox_iou,
    center_distance,
)


def test_bbox_iou_identical_boxes() -> None:
    box = BoundingBox(0.2, 0.2, 0.6, 0.8)
    assert bbox_iou(box, box) == 1.0


def test_bbox_iou_non_overlapping() -> None:
    a = BoundingBox(0.0, 0.0, 0.2, 0.2)
    b = BoundingBox(0.5, 0.5, 0.7, 0.7)
    assert bbox_iou(a, b) == 0.0


def test_bbox_iou_partial_overlap() -> None:
    a = BoundingBox(0.0, 0.0, 0.5, 0.5)
    b = BoundingBox(0.25, 0.25, 0.75, 0.75)
    iou = bbox_iou(a, b)
    assert 0.0 < iou < 1.0


def test_center_distance_normalized() -> None:
    a = BoundingBox(0.0, 0.0, 0.2, 0.2)
    b = BoundingBox(0.2, 0.0, 0.4, 0.2)
    assert abs(center_distance(a, b) - 0.2) < 1e-6


def test_association_cost_prefers_overlap() -> None:
    prev = BoundingBox(0.3, 0.3, 0.5, 0.5)
    near = BoundingBox(0.32, 0.32, 0.52, 0.52)
    far = BoundingBox(0.7, 0.7, 0.9, 0.9)
    assert association_cost(prev, near) < association_cost(prev, far)


def test_assign_one_to_one_distinct_matching() -> None:
    cost_matrix = [
        [0.05, 0.80],
        [0.75, 0.06],
    ]
    result = assign_one_to_one(cost_matrix, ambiguity_margin=0.01)
    assert result.pairs == ((0, 0), (1, 1))
    assert result.is_ambiguous is False


def test_assign_one_to_one_detects_ambiguity() -> None:
    cost_matrix = [
        [0.20, 0.21],
        [0.21, 0.20],
    ]
    result = assign_one_to_one(cost_matrix, ambiguity_margin=0.05)
    assert result.is_ambiguous is True


def test_association_cost_rejects_excessive_distance() -> None:
    prev = BoundingBox(0.0, 0.0, 0.2, 0.2)
    far = BoundingBox(0.8, 0.8, 1.0, 1.0)
    cost = association_cost(prev, far, max_center_distance=0.15)
    assert cost >= 1e8
