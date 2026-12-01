"""Phase 6 results and preview screens (offscreen Qt)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from config.settings import Settings
from src.ui.multiplayer_results_screen import MultiplayerResultsScreen
from src.ui.multiplayer_winner_screen import MultiplayerWinnerScreen
from src.ui.report_preview_screen import ReportPreviewScreen
from src.ui.results_screen import ResultsScreen


@pytest.fixture
def qt_app(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QGuiApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app
    for _ in range(6):
        app.processEvents()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings.load(project_root=tmp_path, environ={})


def test_results_screens_construct(qt_app, settings: Settings) -> None:
    results = ResultsScreen(settings)
    mp_results = MultiplayerResultsScreen(settings)
    mp_winner = MultiplayerWinnerScreen()
    preview = ReportPreviewScreen(settings)
    assert results._hero_score.objectName() == "ResultsHeroScore"
    assert mp_results._report_btn.objectName() == "PrimaryButton"
    assert mp_winner._title.objectName() == "HomeTitle"
    preview.set_pdf_path(None)
    for w in (results, mp_results, mp_winner, preview):
        w.show()
        qt_app.processEvents()