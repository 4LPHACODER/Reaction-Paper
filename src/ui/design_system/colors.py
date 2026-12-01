"""Color tokens for Reaction Paper themes (Phase 6 design system)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DarkTheme:
    """Dark UI surface and semantic colors."""

    app_background: str = "#0B0D12"
    surface_primary: str = "#131722"
    surface_secondary: str = "#1B2030"
    surface_elevated: str = "#242A3B"
    primary_accent: str = "#7C5CFC"
    secondary_accent: str = "#22D3EE"
    primary_text: str = "#F8FAFC"
    secondary_text: str = "#A1A9BC"
    muted_text: str = "#687386"
    success: str = "#22C55E"
    warning: str = "#F59E0B"
    error: str = "#EF4444"
    information: str = "#38BDF8"
    border: str = "#2B3245"


@dataclass(frozen=True, slots=True)
class LightTheme:
    """Light UI surface and semantic colors."""

    app_background: str = "#F5F6FA"
    surface_primary: str = "#FFFFFF"
    surface_secondary: str = "#EEF0F6"
    surface_elevated: str = "#E5E9F2"
    primary_accent: str = "#6846E8"
    secondary_accent: str = "#0891B2"
    primary_text: str = "#111827"
    secondary_text: str = "#475569"
    muted_text: str = "#64748B"
    success: str = "#15803D"
    warning: str = "#B45309"
    error: str = "#DC2626"
    information: str = "#0369A1"
    border: str = "#DCE1EB"


@dataclass(frozen=True, slots=True)
class ExpressionColors:
    """Accent colors for challenge expressions."""

    smile: str = "#FBBF24"
    sad: str = "#60A5FA"
    scream: str = "#F97316"
    angry: str = "#F43F5E"


@dataclass(frozen=True, slots=True)
class PlayerColors:
    """Default multiplayer seat identifiers."""

    player_1: str = "#818CF8"
    player_2: str = "#10B981"
    player_3: str = "#F59E0B"
    player_4: str = "#EC4899"

    def as_tuple(self) -> tuple[str, str, str, str]:
        return (self.player_1, self.player_2, self.player_3, self.player_4)


def _channel(hex_color: str) -> tuple[float, float, float]:
    raw = hex_color.lstrip("#")
    if len(raw) != 6:
        msg = f"Expected #RRGGBB, got {hex_color!r}"
        raise ValueError(msg)
    r = int(raw[0:2], 16) / 255.0
    g = int(raw[2:4], 16) / 255.0
    b = int(raw[4:6], 16) / 255.0
    return r, g, b


def _relative_luminance(channel: float) -> float:
    if channel <= 0.03928:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def contrast_ratio(foreground: str, background: str) -> float:
    """WCAG contrast ratio between two #RRGGBB colors."""
    fg = _channel(foreground)
    bg = _channel(background)
    l_fg = 0.2126 * _relative_luminance(fg[0])
    l_fg += 0.7152 * _relative_luminance(fg[1])
    l_fg += 0.0722 * _relative_luminance(fg[2])
    l_bg = 0.2126 * _relative_luminance(bg[0])
    l_bg += 0.7152 * _relative_luminance(bg[1])
    l_bg += 0.0722 * _relative_luminance(bg[2])
    lighter = max(l_fg, l_bg)
    darker = min(l_fg, l_bg)
    return (lighter + 0.05) / (darker + 0.05)


def rgba_from_hex(hex_color: str, alpha: int) -> str:
    r, g, b = _channel(hex_color)
    ri = int(round(r * 255))
    gi = int(round(g * 255))
    bi = int(round(b * 255))
    return f"rgba({ri}, {gi}, {bi}, {alpha})"