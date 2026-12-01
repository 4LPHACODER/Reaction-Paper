"""Typography families and size scale."""

from __future__ import annotations

from dataclasses import dataclass

DISPLAY_FONT_FAMILY = '"Space Grotesk", "Segoe UI", "Ubuntu", sans-serif'
BODY_FONT_FAMILY = '"Inter", "Segoe UI", "Ubuntu", "Noto Sans", sans-serif'
MONOSPACE_FONT_FAMILY = '"JetBrains Mono", "Consolas", "Ubuntu Mono", monospace'


@dataclass(frozen=True, slots=True)
class TypographyScale:
    """Pixel font sizes for UI roles."""

    base: int = 13
    app_title: int = 22
    section_title: int = 14
    home_title: int = 40
    home_tagline: int = 15
    challenge_name: int = 22
    challenge_emoji: int = 56
    countdown_number: int = 64
    round_overlay: int = 44
    feedback: int = 14
    caption: int = 12
    hero_heading: int = 56
    screen_heading: int = 32
    gameplay_timer: int = 44
    score_display: int = 36