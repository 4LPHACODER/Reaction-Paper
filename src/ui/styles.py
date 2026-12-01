"""Application styles — backward-compatible dark QSS export."""

from __future__ import annotations

from src.ui.design_system.stylesheets import build_qss
from src.ui.design_system.tokens import dark_tokens

DARK_THEME_QSS = build_qss(dark_tokens())

__all__ = ["DARK_THEME_QSS", "build_qss"]