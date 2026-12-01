"""Resolve branded and expression asset paths under the project assets tree."""

from __future__ import annotations

from pathlib import Path

from config.settings import PROJECT_ROOT
from src.core.enums import ExpressionLabel

_BRANDING_DIR = PROJECT_ROOT / "assets" / "branding"
_EXPRESSIONS_DIR = PROJECT_ROOT / "assets" / "expressions"

_LOGO_FILES = {
    "logo": "logo.svg",
    "logo_dark": "logo_dark.svg",
    "logo_light": "logo_light.svg",
    "app_icon": "app_icon.svg",
}

_EXPRESSION_FILES = {
    ExpressionLabel.SMILE: "smile.svg",
    ExpressionLabel.SAD: "sad.svg",
    ExpressionLabel.SCREAM: "scream.svg",
    ExpressionLabel.ANGRY: "angry.svg",
}


def branding_path(name: str) -> Path:
    """Return an absolute path to a branding SVG by logical name."""
    filename = _LOGO_FILES.get(name)
    if filename is None:
        msg = f"Unknown branding asset: {name!r}"
        raise KeyError(msg)
    return _BRANDING_DIR / filename


def expression_path(label: ExpressionLabel) -> Path:
    """Return an absolute path to the expression illustration SVG."""
    filename = _EXPRESSION_FILES.get(label)
    if filename is None:
        msg = f"No design-system expression asset for {label!r}"
        raise KeyError(msg)
    return _EXPRESSIONS_DIR / filename


def all_branding_paths() -> tuple[Path, ...]:
    return tuple(_BRANDING_DIR / name for name in _LOGO_FILES.values())


def all_expression_paths() -> tuple[Path, ...]:
    return tuple(_EXPRESSIONS_DIR / name for name in _EXPRESSION_FILES.values())