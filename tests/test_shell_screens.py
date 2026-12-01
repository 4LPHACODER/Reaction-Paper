"""Phase 6 shell screens instantiate under offscreen Qt."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from config.settings import Settings
from src.ui.credits_screen import CreditsScreen
from src.ui.home_screen import HomeScreen
from src.ui.how_to_play_screen import HowToPlayScreen
from src.ui.onboarding_screen import OnboardingScreen
from src.ui.player_setup_screen import PlayerSetupScreen
from src.ui.preferences import UIPreferences
from src.ui.settings_screen import SettingsScreen
from src.ui.splash_screen import SplashScreen


@pytest.fixture
def qt_app(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QGuiApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app
    for _ in range(8):
        app.processEvents()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings.load(project_root=tmp_path, environ={})


def test_shell_screens_construct(qt_app, settings: Settings) -> None:
    splash = SplashScreen(settings)
    splash.set_progress(50, "Half")
    splash.complete()
    onboarding = OnboardingScreen(settings)
    assert onboarding.page_count() >= 3
    how = HowToPlayScreen(settings)
    prefs = SettingsScreen(settings)
    credits = CreditsScreen(settings)
    home = HomeScreen(settings)
    for w in (splash, onboarding, how, prefs, credits, home):
        w.show()
        qt_app.processEvents()


def test_back_signals(qt_app, settings: Settings) -> None:
    how = HowToPlayScreen(settings)
    fired: list[str] = []
    how.back_requested.connect(lambda: fired.append("how"))
    how.back_requested.emit()
    assert fired == ["how"]

    prefs = SettingsScreen(settings)
    prefs.back_requested.connect(lambda: fired.append("settings"))
    prefs.back_requested.emit()
    assert "settings" in fired


def test_player_setup_consent_defaults_checked_when_capture_enabled(
    qt_app, settings: Settings
) -> None:
    assert settings.enable_reaction_capture is True
    screen = PlayerSetupScreen(settings)
    assert screen.consent_check.isChecked() is True


def test_player_setup_consent_defaults_unchecked_when_capture_disabled(
    qt_app, settings: Settings
) -> None:
    from dataclasses import replace

    disabled = replace(settings, enable_reaction_capture=False)
    screen = PlayerSetupScreen(disabled)
    assert screen.consent_check.isChecked() is False


def test_preferences_save_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "ui_settings.json"
    prefs = UIPreferences(
        ui_theme="light",
        master_volume=0.5,
        onboarding_complete=True,
        show_countdown=False,
    )
    prefs.save(path)
    loaded = UIPreferences.load(path)
    assert loaded.ui_theme == "light"
    assert loaded.master_volume == 0.5
    assert loaded.onboarding_complete is True
    assert loaded.show_countdown is False


def test_settings_screen_save_smoke(qt_app, settings: Settings, tmp_path: Path) -> None:
    screen = SettingsScreen(settings)
    saved: list[UIPreferences] = []
    screen.settings_saved.connect(saved.append)
    screen._enable_sound.setChecked(True)
    screen._on_save()
    assert len(saved) == 1
    out = tmp_path / "prefs.json"
    saved[0].save(out)
    assert out.is_file()