"""Phase 6 gameplay chrome widgets (offscreen Qt)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from config.settings import Settings
from src.core.enums import ExpressionLabel, GameState
from src.ui.components.challenge_card import ChallengeCard
from src.ui.components.countdown_widget import CountdownWidget
from src.ui.components.reaction_feedback import ReactionFeedback
from src.ui.components.score_widget import ScoreWidget
from src.ui.design_system.icon_manager import expression_path
from src.ui.game_screen import GameScreen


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
    root = Path(__file__).resolve().parents[1]
    return Settings.load(project_root=root, environ={})


def test_challenge_card_smile_svg_path(qt_app) -> None:
    card = ChallengeCard()
    card.set_expression(ExpressionLabel.SMILE)
    expected = expression_path(ExpressionLabel.SMILE)
    assert card.expression_asset_path() == expected
    assert expected.name == "smile.svg"


def test_countdown_widget_sets_text(qt_app) -> None:
    widget = CountdownWidget()
    widget.set_value(3.2)
    assert widget.countdown_label().text() == "4"
    widget.set_value(None)
    assert widget.isHidden()


def test_score_widget_set_score(qt_app) -> None:
    score = ScoreWidget()
    score.update_from_player(total_score=42, current_streak=2, correct=5)
    assert score.total_label.text() == "42"


def test_game_screen_instantiates_offscreen(qt_app, settings: Settings) -> None:
    screen = GameScreen(settings)
    screen.resize(900, 700)
    screen.show()
    qt_app.processEvents()
    assert screen.objectName() == "" or isinstance(screen, GameScreen)
    assert screen.preview_label.objectName() == "WebcamPreview"
    assert screen.challenge_card.objectName() == "ChallengeStrip"
    assert hasattr(screen, "music_bar")
    assert screen.music_bar.objectName() == "MusicBar"


class _Snap:
    def __init__(self, state: GameState) -> None:
        self.state = state


def test_round_overlay_show_is_idempotent(qt_app, settings: Settings) -> None:
    """Repeated SUCCESS ticks must not re-enter show/polish (none_dealloc risk)."""
    screen = GameScreen(settings)
    screen.resize(900, 700)
    screen.show()
    qt_app.processEvents()

    snap = _Snap(GameState.ROUND_SUCCESS)
    screen._show_round_overlay("Success!", snap)  # noqa: SLF001
    key_after_first = screen._overlay_state_key  # noqa: SLF001
    assert key_after_first == ("round_success", "Success!")
    assert not screen._round_overlay.isHidden()  # noqa: SLF001

    screen._show_round_overlay("Success!", snap)  # noqa: SLF001
    assert screen._overlay_state_key == key_after_first  # noqa: SLF001

    screen._hide_round_overlay()  # noqa: SLF001
    assert screen._overlay_state_key is None  # noqa: SLF001
    assert screen._round_overlay.isHidden()  # noqa: SLF001


def test_reaction_feedback_set_round_outcome_skips_repeat_polish(qt_app) -> None:
    feedback = ReactionFeedback()
    feedback.set_round_outcome(GameState.ROUND_SUCCESS)
    assert feedback.status_label.text() == "Round complete!"
    assert feedback.status_label.objectName() == "FeedbackCorrect"

    # Second call with same outcome must be a no-op (no crash / stable labels).
    feedback.set_round_outcome(GameState.ROUND_SUCCESS)
    assert feedback.status_label.text() == "Round complete!"
    assert feedback.status_label.objectName() == "FeedbackCorrect"

    feedback.set_round_outcome(GameState.ROUND_FAILED)
    assert feedback.status_label.text() == "Time's up!"
    assert feedback.status_label.objectName() == "FeedbackWrong"