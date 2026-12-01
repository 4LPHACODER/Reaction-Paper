"""Tests for shared multiplayer round sequencing."""

from __future__ import annotations

from src.core.enums import DifficultyLevel, ExpressionLabel
from src.game.difficulty import DifficultyConfig
from src.multiplayer.multiplayer_game_config import (
    MultiplayerCompetitionMode,
    MultiplayerGameConfig,
)
from src.multiplayer.multiplayer_round_manager import MultiplayerRoundManager


def _manager() -> MultiplayerRoundManager:
    difficulty = DifficultyConfig(
        level=DifficultyLevel.NORMAL,
        total_rounds=6,
        round_duration_seconds=5.0,
        match_threshold=0.8,
        expression_hold_ms=500,
    )
    config = MultiplayerGameConfig.from_settings(
        None,
        mode=MultiplayerCompetitionMode.RACE,
        difficulty=difficulty,
        challenge_seed=7,
        progressive_round_interval=2,
        progressive_duration_delta=1.0,
        min_round_duration_seconds=2.0,
    )
    return MultiplayerRoundManager.from_config(config)


def test_shared_challenges_have_even_distribution() -> None:
    manager = _manager()
    expressions = {manager.current_challenge}
    while manager.advance():
        expressions.add(manager.current_challenge)
    assert expressions == {
        ExpressionLabel.SMILE,
        ExpressionLabel.SAD,
        ExpressionLabel.SCREAM,
        ExpressionLabel.ANGRY,
    }


def test_progressive_duration_clamps_to_min() -> None:
    manager = _manager()
    assert manager.current_duration_seconds() == 5.0
    manager.advance()
    assert manager.current_duration_seconds() == 5.0
    manager.advance()
    assert manager.current_duration_seconds() == 4.0
    manager.advance()
    manager.advance()
    assert manager.current_duration_seconds() == 3.0
    while manager.advance():
        pass
    assert manager.current_duration_seconds() >= 2.0
