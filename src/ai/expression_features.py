"""Helpers for working with MediaPipe facial blendshape features."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def blendshapes_to_dict(categories: Iterable[Any] | None) -> dict[str, float]:
    """Convert MediaPipe Category objects or mappings into a float dictionary."""
    if not categories:
        return {}

    result: dict[str, float] = {}
    for item in categories:
        if isinstance(item, Mapping):
            name = str(item.get("category_name") or item.get("name") or "")
            score = float(item.get("score", 0.0))
        else:
            name = str(getattr(item, "category_name", None) or getattr(item, "name", "") or "")
            score = float(getattr(item, "score", 0.0) or 0.0)
        if name:
            result[name] = max(0.0, min(1.0, score))
    return result


def get_feature(blendshapes: Mapping[str, float], name: str, default: float = 0.0) -> float:
    """Safely read a blendshape coefficient."""
    value = float(blendshapes.get(name, default))
    return max(0.0, min(1.0, value))


def weighted_score(blendshapes: Mapping[str, float], weights: Mapping[str, float]) -> float:
    """Compute a clamped weighted sum of blendshape features."""
    total = 0.0
    for feature_name, weight in weights.items():
        total += get_feature(blendshapes, feature_name) * float(weight)
    return max(0.0, min(1.0, total))
