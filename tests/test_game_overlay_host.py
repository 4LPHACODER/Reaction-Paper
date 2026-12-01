"""Regression: GameScreen overlay host must stay transparent."""

from __future__ import annotations

import ast
from pathlib import Path

from src.ui.styles import DARK_THEME_QSS


def test_game_overlay_host_stylesheet_is_transparent() -> None:
    assert "QWidget#GameOverlayHost" in DARK_THEME_QSS
    # Collapse whitespace for a stable substring check.
    compact = "".join(DARK_THEME_QSS.split())
    assert "QWidget#GameOverlayHost{background-color:transparent;}" in compact


def test_game_screen_sets_overlay_host_object_name() -> None:
    """Static source check — avoid QApplication aborts in suite order."""
    source = Path("src/ui/game_screen.py").read_text(encoding="utf-8")
    assert 'setObjectName("GameOverlayHost")' in source
    assert "WA_TranslucentBackground" in source
    assert "_sync_overlay_host_visibility" in source
    # Ensure module still parses.
    ast.parse(source)
