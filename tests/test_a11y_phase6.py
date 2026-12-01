"""Phase 6 accessibility: shell shortcuts, fullscreen, reduced motion wiring."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from config.settings import Settings
from src.ui.animations.animation_manager import AnimationManager
from src.ui.design_system.stylesheets import build_qss
from src.ui.design_system.theme_manager import ThemeManager
from src.ui.design_system.tokens import dark_tokens
from src.ui.home_screen import HomeScreen
from src.ui.main_window import MainWindow
from src.ui.preferences import merge_preferences_into_settings
from src.ui.settings_screen import SettingsScreen


@pytest.fixture
def qt_app(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QGuiApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app
    for _ in range(12):
        app.processEvents()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings.load(project_root=tmp_path, environ={"SAVE_USER_PREFERENCES": "false"})


@pytest.fixture
def main_window(qt_app, settings: Settings):
    window = MainWindow(settings)
    window.show()
    for _ in range(16):
        qt_app.processEvents()
    try:
        yield window
    finally:
        window._report_worker.shutdown()
        window._report_worker.wait(3000)
        window.close()
        for _ in range(8):
            qt_app.processEvents()


def test_main_window_constructs_offscreen(main_window: MainWindow, settings: Settings) -> None:
    assert "Reaction Paper" in main_window.windowTitle()
    assert "Phase 7" not in main_window.windowTitle()
    assert "1.1.0" in main_window.windowTitle()
    assert main_window.minimumWidth() == settings.window_min_width
    assert main_window.minimumHeight() == settings.window_min_height


def test_fullscreen_flag_toggles(main_window: MainWindow, qt_app) -> None:
    assert main_window._is_fullscreen is False
    main_window._toggle_fullscreen()
    qt_app.processEvents()
    assert main_window._is_fullscreen is True
    assert main_window.isFullScreen()
    main_window._exit_fullscreen_or_presentation()
    qt_app.processEvents()
    assert main_window._is_fullscreen is False


def test_presentation_mode_escapes(main_window: MainWindow, qt_app) -> None:
    main_window._toggle_presentation_mode()
    qt_app.processEvents()
    assert main_window._presentation_mode is True
    main_window._exit_fullscreen_or_presentation()
    qt_app.processEvents()
    assert main_window._presentation_mode is False


def test_reduced_motion_from_settings_save(qt_app, tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={"ENABLE_REDUCED_MOTION": "true"},
    )
    screen = SettingsScreen(settings)
    screen._reduced_motion.setChecked(True)
    prefs = screen.collect_preferences()
    updated = merge_preferences_into_settings(settings, prefs)
    assert updated is not settings
    manager = AnimationManager.from_settings(updated)
    assert manager.reduced_motion is True
    theme = ThemeManager.from_settings(updated)
    assert theme.reduced_motion is True
    qss = build_qss(theme.tokens, reduced_motion=True)
    assert "transition: none" in qss


def test_high_contrast_qss_stronger_borders() -> None:
    qss = build_qss(dark_tokens(), high_contrast=True)
    assert "QWidget:focus" in qss
    assert "2px solid" in qss


def test_home_accessible_names(qt_app, settings: Settings) -> None:
    home = HomeScreen(settings)
    home.show()
    qt_app.processEvents()
    assert home._single_btn.accessibleName() == "Start single player game"
    assert home._settings_btn.accessibleName() == "Open settings"


def test_home_accessible_labels_disabled(qt_app, tmp_path: Path) -> None:
    settings = Settings.load(
        project_root=tmp_path,
        environ={"ENABLE_ACCESSIBILITY_LABELS": "false"},
    )
    home = HomeScreen(settings)
    assert home._single_btn.accessibleName() == ""