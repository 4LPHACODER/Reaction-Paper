"""Tests for session result serialization and aggregation."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from src.core.enums import (
    DifficultyLevel,
    ExpressionLabel,
    FailureReason,
    RoundResultStatus,
)
from src.game.difficulty import DifficultyConfig
from src.game.player import Player
from src.game.scoring import ScoringSystem
from src.results.result_manager import SCHEMA_VERSION, ResultManager
from src.results.round_result import RoundResult


def _difficulty() -> DifficultyConfig:
    return DifficultyConfig(
        level=DifficultyLevel.EASY,
        total_rounds=2,
        round_duration_seconds=5.0,
        match_threshold=0.65,
        expression_hold_ms=300,
    )


def _round_result(
    *,
    capture_path: Path | None,
    status: RoundResultStatus = RoundResultStatus.CORRECT,
) -> RoundResult:
    sid = uuid4()
    pid = uuid4()
    return RoundResult(
        round_id=uuid4(),
        round_number=1,
        session_id=sid,
        player_id=pid,
        target_expression=ExpressionLabel.SMILE,
        detected_expression=ExpressionLabel.SMILE,
        expression_match_score=0.95,
        is_correct=status == RoundResultStatus.CORRECT,
        result_status=status,
        failure_reason=FailureReason.NONE,
        reaction_time_seconds=1.2,
        round_duration_seconds=5.0,
        remaining_time_seconds=3.8,
        base_score=100,
        speed_bonus=10,
        streak_bonus=0,
        total_score=110,
        capture_path=capture_path,
        capture_timestamp=datetime.now(UTC) if capture_path else None,
        completed_at=datetime.now(UTC),
    )


def test_game_result_json_round_trip(tmp_path: Path) -> None:
    manager = ResultManager(tmp_path)
    player = Player.create("Tester")
    difficulty = _difficulty()
    started = datetime.now(UTC)
    fake_image = tmp_path / "round_001_smile.jpg"
    fake_image.write_bytes(b"fake")

    rr = _round_result(capture_path=fake_image)
    game = manager.build_game_result(
        session_id=rr.session_id,
        player=player,
        difficulty=difficulty,
        consent=True,
        started_at=started,
        round_results=[rr],
        scoring=ScoringSystem(),
        success_times=[1.2],
    )
    manager.save(game)
    loaded = manager.load(rr.session_id)

    assert loaded.total_score == 110
    assert loaded.capture_consent is True
    assert loaded.round_results[0].capture_path == fake_image

    raw = (tmp_path / f"session_{rr.session_id}.json").read_text(encoding="utf-8")
    assert SCHEMA_VERSION in raw


def test_null_capture_paths_after_delete(tmp_path: Path) -> None:
    manager = ResultManager(tmp_path)
    player = Player.create("Tester")
    difficulty = _difficulty()
    missing = tmp_path / "missing.jpg"
    rr = _round_result(capture_path=missing)
    game = manager.build_game_result(
        session_id=rr.session_id,
        player=player,
        difficulty=difficulty,
        consent=True,
        started_at=datetime.now(UTC),
        round_results=[rr],
        scoring=ScoringSystem(),
        success_times=[],
    )
    cleared = manager.null_capture_paths(game)
    assert cleared.round_results[0].capture_path is None
