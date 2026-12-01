"""Apply design tokens to Qt widgets."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import QApplication, QWidget

from src.ui.design_system.stylesheets import build_qss
from src.ui.design_system.tokens import ThemeTokens, dark_tokens, light_tokens, tokens_for_name

if TYPE_CHECKING:
    from config.settings import Settings

_VALID_THEMES = frozenset({"dark", "light"})


class ThemeManager:
    """Owns active theme tokens and applies generated QSS to Qt roots."""

    def __init__(
        self,
        theme_name: str = "dark",
        *,
        reduced_motion: bool = False,
        high_contrast: bool = False,
    ) -> None:
        self._theme_name = self._normalize_theme(theme_name)
        self.reduced_motion = reduced_motion
        self.high_contrast = high_contrast
        self._tokens = tokens_for_name(self._theme_name)

    @property
    def theme_name(self) -> str:
        return self._theme_name

    @property
    def tokens(self) -> ThemeTokens:
        return self._tokens

    @classmethod
    def from_settings(cls, settings: Settings) -> ThemeManager:
        reduced = bool(getattr(settings, "enable_reduced_motion", False))
        high = bool(getattr(settings, "enable_high_contrast_mode", False))
        return cls(settings.ui_theme, reduced_motion=reduced, high_contrast=high)

    def toggle(self) -> str:
        """Switch dark ↔ light; returns the new theme name."""
        self._theme_name = "light" if self._theme_name == "dark" else "dark"
        self._tokens = light_tokens() if self._theme_name == "light" else dark_tokens()
        return self._theme_name

    def set_theme(self, theme_name: str) -> None:
        self._theme_name = self._normalize_theme(theme_name)
        self._tokens = tokens_for_name(self._theme_name)

    def set_reduced_motion(self, enabled: bool) -> None:
        self.reduced_motion = enabled

    def set_high_contrast(self, enabled: bool) -> None:
        self.high_contrast = enabled

    def apply_to(self, target: QApplication | QWidget) -> None:
        qss = build_qss(
            self._tokens,
            reduced_motion=self.reduced_motion,
            high_contrast=self.high_contrast,
        )
        target.setStyleSheet(qss)

    @staticmethod
    def _normalize_theme(theme_name: str) -> str:
        normalized = theme_name.strip().lower()
        if normalized not in _VALID_THEMES:
            return "dark"
        return normalized