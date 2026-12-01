"""Aggregated theme tokens for stylesheet generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.ui.design_system.colors import (
    DarkTheme,
    ExpressionColors,
    LightTheme,
    PlayerColors,
    contrast_ratio,
)
from src.ui.design_system.spacing import RadiusScale, SpacingScale
from src.ui.design_system.typography import (
    BODY_FONT_FAMILY,
    DISPLAY_FONT_FAMILY,
    MONOSPACE_FONT_FAMILY,
    TypographyScale,
)

if TYPE_CHECKING:
    from config.settings import Settings

ThemePalette = DarkTheme | LightTheme


@dataclass(frozen=True, slots=True)
class ThemeTokens:
    """Full design token bundle for one visual theme."""

    name: str
    palette: ThemePalette
    typography: TypographyScale
    spacing: SpacingScale
    radii: RadiusScale
    expressions: ExpressionColors
    players: PlayerColors
    body_font: str = BODY_FONT_FAMILY
    display_font: str = DISPLAY_FONT_FAMILY
    monospace_font: str = MONOSPACE_FONT_FAMILY

    def primary_text_contrast(self) -> float:
        return contrast_ratio(self.palette.primary_text, self.palette.app_background)

    def muted_text_contrast(self) -> float:
        return contrast_ratio(self.palette.muted_text, self.palette.surface_primary)


def dark_tokens() -> ThemeTokens:
    return ThemeTokens(
        name="dark",
        palette=DarkTheme(),
        typography=TypographyScale(),
        spacing=SpacingScale(),
        radii=RadiusScale(),
        expressions=ExpressionColors(),
        players=PlayerColors(),
    )


def light_tokens() -> ThemeTokens:
    return ThemeTokens(
        name="light",
        palette=LightTheme(),
        typography=TypographyScale(),
        spacing=SpacingScale(),
        radii=RadiusScale(),
        expressions=ExpressionColors(),
        players=PlayerColors(),
    )


def tokens_for_name(theme_name: str) -> ThemeTokens:
    normalized = theme_name.strip().lower()
    if normalized == "light":
        return light_tokens()
    return dark_tokens()


def tokens_from_settings(settings: Settings) -> ThemeTokens:
    return tokens_for_name(settings.ui_theme)