"""Spacing scale and corner radii."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SpacingScale:
    """Consistent layout spacing in pixels."""

    xxs: int = 4
    xs: int = 8
    sm: int = 12
    md: int = 16
    lg: int = 24
    xl: int = 32
    xxl: int = 40
    xxxl: int = 48
    huge: int = 64


@dataclass(frozen=True, slots=True)
class RadiusScale:
    """Border radii for components."""

    small: int = 6
    medium: int = 10
    large: int = 16
    xlarge: int = 24