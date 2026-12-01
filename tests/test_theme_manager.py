"""Design system and ThemeManager tests."""

from __future__ import annotations

from src.core.enums import ExpressionLabel
from src.ui.design_system.icon_manager import (
    all_branding_paths,
    all_expression_paths,
    branding_path,
    expression_path,
)
from src.ui.design_system.stylesheets import build_qss
from src.ui.design_system.theme_manager import ThemeManager
from src.ui.design_system.tokens import dark_tokens, light_tokens
from src.ui.styles import DARK_THEME_QSS

_KEY_SELECTORS = (
    "QWidget#GameOverlayHost",
    "QLabel#HomeTitle",
    "QFrame#Card",
    "QPushButton#PrimaryButton",
    "QLabel#WebcamPreview",
)


def test_qss_includes_keyboard_focus_outline() -> None:
    assert "QWidget:focus" in build_qss(dark_tokens())


def test_dark_and_light_qss_include_key_selectors() -> None:
    dark_qss = build_qss(dark_tokens())
    light_qss = build_qss(light_tokens())
    for selector in _KEY_SELECTORS:
        assert selector in dark_qss
        assert selector in light_qss


def test_dark_theme_qss_matches_backward_compat_export() -> None:
    assert "QWidget#GameOverlayHost" in DARK_THEME_QSS
    compact = "".join(DARK_THEME_QSS.split())
    assert "QWidget#GameOverlayHost{background-color:transparent;}" in compact


def test_token_contrast_basics() -> None:
    dark = dark_tokens()
    light = light_tokens()
    assert dark.primary_text_contrast() >= 4.5
    assert light.primary_text_contrast() >= 4.5
    assert dark.muted_text_contrast() >= 3.0
    assert light.muted_text_contrast() >= 3.0


def test_theme_manager_toggle_and_reduced_motion() -> None:
    manager = ThemeManager("dark")
    assert manager.theme_name == "dark"
    assert "transition: none" not in build_qss(manager.tokens)
    manager.set_reduced_motion(True)
    qss = build_qss(manager.tokens, reduced_motion=manager.reduced_motion)
    assert "transition: none" in qss
    assert manager.toggle() == "light"
    assert manager.tokens.name == "light"


def test_icon_paths_exist() -> None:
    for path in all_branding_paths():
        assert path.is_file(), path
    for path in all_expression_paths():
        assert path.is_file(), path
    assert branding_path("logo").name == "logo.svg"
    assert expression_path(ExpressionLabel.SMILE).name == "smile.svg"