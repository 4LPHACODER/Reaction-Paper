"""ReportWorker session context must accept GameSession snapshots."""

from __future__ import annotations

from src.core.enums import DifficultyLevel, ExpressionLabel, GameState
from src.game.difficulty import DifficultyConfig
from src.game.game_engine import EngineSnapshot
from src.game.player import Player
from src.game.session import GameSession
from src.ui.report_worker import _session_context


def test_session_context_from_engine_snapshot() -> None:
    player = Player.create("Tester")
    difficulty = DifficultyConfig(
        level=DifficultyLevel.NORMAL,
        total_rounds=8,
        round_duration_seconds=5.0,
        match_threshold=0.8,
        expression_hold_ms=500,
    )
    session = GameSession.create(player, difficulty, consent=True)
    assert session.game_mode == "single_player"

    snapshot = EngineSnapshot(
        state=GameState.ROUND_ACTIVE,
        round_id=None,
        round_number=1,
        total_rounds=5,
        target_expression=ExpressionLabel.SMILE,
        validation_armed=True,
        incorrect_feedback=False,
        countdown_remaining=None,
        remaining_seconds=2.0,
        session=session,
        player=player,
        round_results=[],
        last_detection=None,
        game_over=False,
    )
    ctx = _session_context(snapshot)
    assert ctx is not None
    session_id, name, mode, diff, _started, consent = ctx
    assert session_id == session.session_id
    assert name == "Tester"
    assert mode == "single_player"
    assert diff == DifficultyLevel.NORMAL.value
    assert consent is True
