"""Qt Style Sheet builders from design tokens."""

from __future__ import annotations

from src.ui.design_system.colors import DarkTheme, ExpressionColors, LightTheme, rgba_from_hex
from src.ui.design_system.tokens import ThemeTokens


def _button_hover(palette: DarkTheme | LightTheme) -> str:
    if isinstance(palette, DarkTheme):
        return "#2d3548"
    return "#D8DEE9"


def _button_pressed(palette: DarkTheme | LightTheme) -> str:
    if isinstance(palette, DarkTheme):
        return "#1a2030"
    return "#CBD5E1"


def _primary_hover(palette: DarkTheme | LightTheme) -> str:
    if isinstance(palette, DarkTheme):
        return "#8f72fd"
    return "#5639d4"


def _danger_button_bg(palette: DarkTheme | LightTheme) -> str:
    if isinstance(palette, DarkTheme):
        return "#8d2f3a"
    return "#B91C1C"


def _progress_track(palette: DarkTheme | LightTheme) -> str:
    if isinstance(palette, DarkTheme):
        return palette.surface_primary
    return palette.surface_secondary


def _input_bg(palette: DarkTheme | LightTheme) -> str:
    if isinstance(palette, DarkTheme):
        return "#10141c"
    return palette.surface_primary


def _difficulty_chosen_bg(palette: DarkTheme | LightTheme) -> str:
    if isinstance(palette, DarkTheme):
        return "#1c2840"
    return "#EDE9FE"


def _checked_border(palette: DarkTheme | LightTheme) -> str:
    if isinstance(palette, DarkTheme):
        return "#5b8fd6"
    return palette.primary_accent


def _focus_accent(palette: DarkTheme | LightTheme) -> str:
    return palette.primary_accent


def _hc_border(palette: DarkTheme | LightTheme, *, high_contrast: bool) -> str:
    if not high_contrast:
        return palette.border
    if isinstance(palette, DarkTheme):
        return "#E2E8F0"
    return "#0F172A"


def build_qss(
    theme: ThemeTokens,
    *,
    reduced_motion: bool = False,
    high_contrast: bool = False,
) -> str:
    """Generate full application QSS for the given token set."""
    p = theme.palette
    t = theme.typography
    r = theme.radii
    border = _hc_border(p, high_contrast=high_contrast)
    border_width = "2px" if high_contrast else "1px"
    focus_accent = _focus_accent(p)
    overlay_bg = rgba_from_hex(p.app_background, 220 if isinstance(p, DarkTheme) else 235)
    pause_bg = rgba_from_hex(p.app_background, 245 if isinstance(p, DarkTheme) else 250)
    motion_block = ""
    if reduced_motion:
        motion_block = """
* {
    transition: none;
    animation: none;
}
"""

    return f"""
QWidget {{
    background-color: {p.surface_primary};
    color: {p.primary_text};
    font-family: {theme.body_font};
    font-size: {t.base}px;
}}

QWidget:focus {{
    outline: 2px solid {focus_accent};
    outline-offset: 1px;
}}

QMainWindow {{
    background-color: {p.app_background};
}}

QLabel#AppTitle {{
    font-family: {theme.display_font};
    font-size: {t.app_title}px;
    font-weight: 700;
    color: {p.primary_text};
}}

QLabel#PhaseBadge {{
    background-color: {p.surface_elevated};
    color: {p.information};
    border-radius: {r.medium}px;
    padding: 4px 10px;
    font-weight: 600;
}}

QLabel#StatusOk {{
    color: {p.success};
    font-weight: 600;
}}

QLabel#StatusWarn {{
    color: {p.warning};
    font-weight: 600;
}}

QLabel#StatusError {{
    color: {p.error};
    font-weight: 600;
}}

QFrame#Card {{
    background-color: {p.surface_primary};
    border: {border_width} solid {border};
    border-radius: {r.large}px;
}}

QPushButton {{
    background-color: {p.surface_elevated};
    border: {border_width} solid {border};
    border-radius: {r.medium}px;
    padding: 8px 14px;
    color: {p.primary_text};
    font-weight: 600;
}}

QPushButton:focus {{
    border: 2px solid {focus_accent};
}}

QPushButton:hover {{
    background-color: {_button_hover(p)};
}}

QPushButton:pressed {{
    background-color: {_button_pressed(p)};
}}

QPushButton:checked {{
    background-color: {p.primary_accent};
    border-color: {_checked_border(p)};
}}

QPushButton#PrimaryButton {{
    background-color: {p.primary_accent};
    border: none;
    color: {p.primary_text if isinstance(p, DarkTheme) else "#FFFFFF"};
    min-height: 48px;
    padding: 12px 22px;
    font-size: {t.section_title + 2}px;
    letter-spacing: 0.3px;
}}

QPushButton#PrimaryButton:hover {{
    background-color: {_primary_hover(p)};
}}

QPushButton#DangerButton {{
    background-color: {_danger_button_bg(p)};
    border: none;
    color: #FFFFFF;
}}

QProgressBar {{
    border: 1px solid {p.border};
    border-radius: {r.small + 2}px;
    background-color: {_progress_track(p)};
    text-align: center;
    color: {p.secondary_text};
    height: 16px;
}}

QProgressBar::chunk {{
    background-color: {p.success};
    border-radius: {r.small + 1}px;
}}

QScrollArea {{
    border: none;
    background: transparent;
}}

QLabel#SectionTitle {{
    font-size: {t.section_title}px;
    font-weight: 700;
    color: {p.secondary_text};
}}

QLabel#Muted {{
    color: {p.muted_text};
}}

QLabel#HomeTitle {{
    font-family: {theme.display_font};
    font-size: {t.home_title + 8}px;
    font-weight: 800;
    letter-spacing: 3px;
    color: {p.primary_text};
}}

QWidget#HomeSurface {{
    background-color: {p.app_background};
}}

QFrame#HomeHero {{
    background-color: {p.surface_secondary};
    border: 1px solid {rgba_from_hex(p.secondary_accent, 55)};
    border-radius: {r.xlarge}px;
}}

QPushButton#SecondaryButton {{
    background-color: transparent;
    border: 1px solid {p.border};
    color: {p.secondary_text};
    font-weight: 600;
}}

QPushButton#SecondaryButton:hover {{
    border-color: {p.secondary_accent};
    color: {p.primary_text};
    background-color: {rgba_from_hex(p.secondary_accent, 28)};
}}

QFrame#HomeUtilityBar {{
    background-color: transparent;
    border: none;
}}

QFrame#SetupConsentRow {{
    background-color: {p.surface_secondary};
    border: 1px solid {p.border};
    border-radius: {r.medium}px;
    padding: 12px 14px;
}}

QFrame#GamePreviewFrame {{
    background-color: {p.app_background};
    border: 2px solid {rgba_from_hex(p.secondary_accent, 70)};
    border-radius: {r.large}px;
}}

QFrame#GamePreviewFrame[flashState="correct"] {{
    border: 3px solid {p.success};
}}

QFrame#GamePreviewFrame[flashState="incorrect"] {{
    border: 3px solid {p.error};
}}

QFrame#GamePreviewFrame[flashState="capture"] {{
    border: 3px solid {p.secondary_accent};
}}

QLabel#GameBrand {{
    font-family: {theme.display_font};
    font-size: {t.section_title}px;
    font-weight: 800;
    color: {p.secondary_accent};
    letter-spacing: 0.04em;
    padding-right: 8px;
}}

QLabel#DifficultyBadge {{
    background-color: {p.surface_elevated};
    border: 1px solid {p.warning};
    border-radius: {r.medium}px;
    color: {p.warning};
    font-weight: 700;
    padding: 4px 10px;
}}

QFrame#ChallengeStripRow {{
    background-color: transparent;
    border: none;
}}

QFrame#ChallengeStrip {{
    background-color: {p.surface_secondary};
    border: 1px solid {p.border};
    border-radius: {r.large}px;
}}

QFrame#ChallengeStrip[expressionAccent="smile"] {{
    border: 2px solid {ExpressionColors().smile};
}}

QFrame#ChallengeStrip[expressionAccent="sad"] {{
    border: 2px solid {ExpressionColors().sad};
}}

QFrame#ChallengeStrip[expressionAccent="scream"] {{
    border: 2px solid {ExpressionColors().scream};
}}

QFrame#ChallengeStrip[expressionAccent="angry"] {{
    border: 2px solid {ExpressionColors().angry};
}}

QFrame#ChallengeStrip[expressionAccent="neutral"] {{
    border: 2px solid {p.secondary_text};
}}

QLabel#ChallengeInstruction {{
    color: {p.secondary_text};
    font-size: {t.base}px;
}}

QFrame#GameScoreColumn {{
    background-color: transparent;
    border: none;
}}

QFrame#ScoreRail {{
    background-color: {p.surface_secondary};
    border: 1px solid {p.border};
    border-radius: {r.large}px;
    min-width: 148px;
    max-width: 220px;
}}

QLabel#ScoreMatchLabel {{
    font-family: {theme.monospace_font};
    font-size: {t.base}px;
    font-weight: 700;
    color: {p.primary_text};
    padding: 4px 0;
}}

QLabel#ScoreStatusLabel {{
    color: {p.secondary_text};
    font-weight: 600;
}}

QFrame#MusicBar {{
    background-color: {p.surface_secondary};
    border: 1px solid {p.border};
    border-radius: {r.medium}px;
}}

QLabel#MusicBarTitle {{
    font-weight: 700;
    color: {p.primary_text};
    min-width: 120px;
}}

QLabel#MusicBarBeats {{
    color: {p.secondary_accent};
    font-family: {theme.monospace_font};
    min-width: 40px;
}}

QProgressBar#MusicBarProgress {{
    background-color: {p.surface_elevated};
    border: none;
    border-radius: 4px;
}}

QProgressBar#MusicBarProgress::chunk {{
    background-color: {p.secondary_accent};
    border-radius: 4px;
}}

QLabel#ScoreRailTotal {{
    font-family: {theme.display_font};
    font-size: {t.score_display}px;
    font-weight: 800;
    color: {p.primary_text};
}}

QLabel#ScoreStreakChip {{
    background-color: {p.surface_elevated};
    border: 1px solid {p.border};
    border-radius: {r.medium}px;
    padding: 6px 8px;
    color: {p.secondary_text};
    font-weight: 700;
}}

QLabel#ScoreStreakChip[hot="true"] {{
    border-color: {p.warning};
    color: {p.warning};
}}

QFrame#GameSideRail {{
    background-color: {p.surface_secondary};
    border: 1px solid {p.border};
    border-radius: {r.large}px;
}}

QFrame#ProgressRail {{
    background-color: {p.surface_primary};
    border: 1px solid {p.border};
    border-radius: {r.medium}px;
}}

QLabel#RoundTimerSeconds {{
    font-family: {theme.monospace_font};
    font-size: {t.gameplay_timer}px;
    font-weight: 800;
    color: {p.warning};
}}

QProgressBar#RoundTimerBar {{
    background-color: {p.surface_elevated};
    border: none;
    border-radius: 4px;
    min-height: 14px;
    max-height: 18px;
}}

QProgressBar#RoundTimerBar::chunk {{
    background-color: {p.warning};
    border-radius: 4px;
}}

QProgressBar#RoundTimerBar[urgency="ok"]::chunk {{
    background-color: {p.success};
}}

QProgressBar#RoundTimerBar[urgency="warn"]::chunk {{
    background-color: {p.warning};
}}

QProgressBar#RoundTimerBar[urgency="critical"]::chunk {{
    background-color: {p.error};
}}

QWidget#ReactionFeedback {{
    background-color: {p.surface_primary};
    border: 1px solid {p.border};
    border-radius: {r.medium}px;
    min-height: 48px;
}}

QFrame#ResultsHero {{
    background-color: {p.surface_secondary};
    border: 1px solid {rgba_from_hex(p.secondary_accent, 60)};
    border-radius: {r.xlarge}px;
}}

QLabel#ResultsHeroScore {{
    font-family: {theme.display_font};
    font-size: {t.score_display + 28}px;
    font-weight: 800;
    color: {p.secondary_accent};
}}

QLabel#ResultsHeroMeta {{
    color: {p.secondary_text};
    font-size: {t.base}px;
}}

QFrame#MultiplayerResultsHero {{
    background-color: {p.surface_secondary};
    border: 1px solid {p.border};
    border-radius: {r.large}px;
}}

QFrame#WinnerHero {{
    background-color: {p.surface_secondary};
    border: 1px solid {p.border};
    border-radius: {r.large}px;
}}

QLabel#WinnerCelebration {{
    font-family: {theme.display_font};
    font-size: {t.section_title + 4}px;
    font-weight: 700;
    color: {p.warning};
}}

QFrame#PodiumSlotFirst {{
    border: 2px solid {p.primary_accent};
    background-color: {p.surface_elevated};
}}

QFrame#PodiumSlotSecond,
QFrame#PodiumSlotThird {{
    border: 1px solid {p.border};
}}

QFrame#ReportPreviewChrome {{
    background-color: {p.surface_primary};
    border: 1px solid {p.border};
    border-radius: {r.medium}px;
}}

QLabel#ReportPreviewTemplate {{
    color: {p.information};
    font-weight: 600;
}}

QFrame#ToastNotification {{
    background-color: {p.surface_elevated};
    border: 1px solid {p.success};
    border-radius: {r.medium}px;
}}

QLabel#ToastNotificationText {{
    color: {p.primary_text};
    font-weight: 600;
}}

QLabel#GalleryCaptureThumb {{
    background-color: {_input_bg(p)};
    border: 1px solid {p.border};
    border-radius: {r.medium}px;
    color: {p.muted_text};
    padding: 4px;
}}

QLabel#HomeTagline {{
    font-size: {t.home_tagline}px;
    color: {p.secondary_accent};
    font-weight: 500;
}}

QFrame#DifficultyCard {{
    background-color: {p.surface_primary};
    border: 2px solid {p.border};
    border-radius: {r.large - 4}px;
    padding: 12px;
    min-height: 148px;
}}

QFrame#DifficultyCard[chosen="true"] {{
    border-color: {_checked_border(p)};
    background-color: {_difficulty_chosen_bg(p)};
}}

QFrame#ChallengeCard {{
    background-color: {p.surface_primary};
    border: 1px solid {p.border};
    border-radius: {r.large}px;
    padding: {theme.spacing.sm}px;
}}

QFrame#ChallengeCard[expressionAccent="smile"] {{
    border: 2px solid {ExpressionColors().smile};
}}

QFrame#ChallengeCard[expressionAccent="sad"] {{
    border: 2px solid {ExpressionColors().sad};
}}

QFrame#ChallengeCard[expressionAccent="scream"] {{
    border: 2px solid {ExpressionColors().scream};
}}

QFrame#ChallengeCard[expressionAccent="angry"] {{
    border: 2px solid {ExpressionColors().angry};
}}

QFrame#ChallengeCard[expressionAccent="neutral"] {{
    border: 2px solid {p.secondary_text};
}}

QLabel#ChallengeEmoji {{
    font-size: {t.challenge_emoji}px;
}}

QLabel#ChallengeName {{
    font-family: {theme.display_font};
    font-size: {t.challenge_name}px;
    font-weight: 700;
    color: {p.primary_text};
}}

QFrame#ChallengeCard[expressionAccent="smile"] QLabel#ChallengeName {{
    color: {ExpressionColors().smile};
}}

QFrame#ChallengeCard[expressionAccent="sad"] QLabel#ChallengeName {{
    color: {ExpressionColors().sad};
}}

QFrame#ChallengeCard[expressionAccent="scream"] QLabel#ChallengeName {{
    color: {ExpressionColors().scream};
}}

QFrame#ChallengeCard[expressionAccent="angry"] QLabel#ChallengeName {{
    color: {ExpressionColors().angry};
}}

QLabel#CountdownNumber {{
    font-family: {theme.monospace_font};
    font-size: {t.countdown_number}px;
    font-weight: 800;
    color: {p.warning};
}}

QProgressBar#CountdownProgress {{
    background-color: {p.surface_elevated};
    border: none;
    border-radius: 3px;
    max-height: 6px;
}}

QProgressBar#CountdownProgress::chunk {{
    background-color: {p.warning};
    border-radius: 3px;
}}

QLabel#FeedbackCorrect {{
    color: {p.success};
    font-weight: 700;
    font-size: {t.feedback}px;
}}

QLabel#FeedbackWrong {{
    color: {p.error};
    font-weight: 700;
    font-size: {t.feedback}px;
}}

QLabel#FeedbackHolding {{
    color: {p.information};
    font-weight: 600;
}}

QLabel#FeedbackNeutral {{
    color: {p.warning};
    font-weight: 600;
}}

QLabel#FeedbackStatus {{
    color: {p.secondary_text};
    font-weight: 600;
}}

QWidget#GameOverlayHost {{
    background-color: transparent;
}}

QLabel#RoundOverlay {{
    background-color: {overlay_bg};
    font-family: {theme.display_font};
    font-size: {t.round_overlay}px;
    font-weight: 800;
    color: {p.secondary_accent};
    border-radius: {r.large}px;
    letter-spacing: 1px;
}}

QFrame#PausePanel {{
    background-color: {pause_bg};
    border: 1px solid {p.border};
    border-radius: {r.large}px;
    padding: {theme.spacing.lg}px;
    min-width: 260px;
}}

QLabel#WebcamPreview {{
    background-color: {p.app_background};
    border: 1px solid {p.border};
    border-radius: {r.large - 4}px;
    color: {p.muted_text};
}}

QLineEdit {{
    background-color: {_input_bg(p)};
    border: {border_width} solid {border};
    border-radius: {r.small + 2}px;
    padding: 8px 10px;
    color: {p.primary_text};
}}

QCheckBox {{
    spacing: 8px;
}}
{motion_block}
""".strip() + "\n"