"""Report builder mapping and consent rules."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from PIL import Image

from src.core.enums import (
    DifficultyLevel,
    ExpressionLabel,
    FailureReason,
    RoundResultStatus,
)
from src.reports.report_builder import from_game_result, from_round_result
from src.reports.report_config import ReportConfig
from src.results.game_result import GameResult
from src.results.round_result import RoundResult


def _round(capture_path: Path | None) -> RoundResult:
    return RoundResult(
        round_id=uuid4(),
        round_number=1,
        session_id=uuid4(),
        player_id=uuid4(),
        target_expression=ExpressionLabel.SMILE,
        detected_expression=ExpressionLabel.SMILE,
        expression_match_score=0.9,
        is_correct=True,
        result_status=RoundResultStatus.CORRECT,
        failure_reason=FailureReason.NONE,
        reaction_time_seconds=1.0,
        round_duration_seconds=5.0,
        remaining_time_seconds=4.0,
        base_score=100,
        speed_bonus=5,
        streak_bonus=0,
        total_score=105,
        capture_path=capture_path,
        capture_timestamp=datetime.now(UTC),
        completed_at=datetime.now(UTC),
    )


def test_consent_excludes_image_even_when_path_exists(tmp_path: Path) -> None:
    img = tmp_path / "face.jpg"
    Image.new("RGB", (20, 20), (200, 100, 50)).save(img, format="JPEG")
    rr = _round(img)
    cfg = ReportConfig()
    data = from_round_result(
        rr,
        config=cfg,
        player_name="Tester",
        game_mode="single_player",
        difficulty="normal",
        started_at=datetime.now(UTC),
        capture_consent=False,
    )
    item = data.rounds[0]
    assert item.image_available is False
    assert item.image_path is None
    assert item.total_score == 105


def test_config_can_disable_face_images(tmp_path: Path) -> None:
    img = tmp_path / "face.jpg"
    Image.new("RGB", (20, 20), (50, 50, 200)).save(img, format="JPEG")
    rr = _round(img)
    cfg = ReportConfig(include_face_images=False)
    data = from_game_result(
        GameResult(
            session_id=rr.session_id,
            player_id=rr.player_id,
            player_name="Tester",
            game_mode="single_player",
            difficulty=DifficultyLevel.NORMAL,
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            total_rounds=1,
            completed_rounds=1,
            correct_reactions=1,
            incorrect_reactions=0,
            timeout_count=0,
            total_score=105,
            success_rate=100.0,
            average_reaction_time=1.0,
            fastest_reaction_time=1.0,
            longest_streak=1,
            capture_consent=True,
            round_results=[rr],
        ),
        config=cfg,
    )
    assert data.rounds[0].image_available is False


def test_scores_not_recalculated() -> None:
    rr = _round(None)
    cfg = ReportConfig()
    started = datetime.now(UTC)
    data = from_round_result(
        rr,
        config=cfg,
        player_name="A",
        game_mode="single_player",
        difficulty="easy",
        started_at=started,
        capture_consent=False,
    )
    assert data.summary.total_score == rr.total_score
    assert data.rounds[0].base_score == rr.base_score
