"""Template selection smoke tests."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from PIL import Image

from src.core.enums import DifficultyLevel, ExpressionLabel, FailureReason, RoundResultStatus
from src.reports.pdf_generator import generate_game_report
from src.reports.report_builder import from_game_result
from src.reports.report_config import ReportConfig
from src.reports.report_validator import validate_pdf
from src.results.game_result import GameResult


def _mini_game(tmp_path: Path) -> GameResult:
    sid = uuid4()
    img = tmp_path / "a.jpg"
    Image.new("RGB", (50, 50), (100, 100, 100)).save(img, format="JPEG")
    rr = RoundResult(
        round_id=uuid4(),
        round_number=1,
        session_id=sid,
        player_id=uuid4(),
        target_expression=ExpressionLabel.ANGRY,
        detected_expression=ExpressionLabel.ANGRY,
        expression_match_score=0.8,
        is_correct=True,
        result_status=RoundResultStatus.CORRECT,
        failure_reason=FailureReason.NONE,
        reaction_time_seconds=2.0,
        round_duration_seconds=5.0,
        remaining_time_seconds=3.0,
        base_score=100,
        speed_bonus=0,
        streak_bonus=0,
        total_score=100,
        capture_path=img,
        capture_timestamp=datetime.now(UTC),
        completed_at=datetime.now(UTC),
    )
    return GameResult(
        session_id=sid,
        player_id=rr.player_id,
        player_name="T",
        game_mode="single_player",
        difficulty=DifficultyLevel.EASY,
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        total_rounds=1,
        completed_rounds=1,
        correct_reactions=1,
        incorrect_reactions=0,
        timeout_count=0,
        total_score=100,
        success_rate=100.0,
        average_reaction_time=2.0,
        fastest_reaction_time=2.0,
        longest_streak=1,
        capture_consent=True,
        round_results=[rr],
    )


from src.results.round_result import RoundResult  # noqa: E402

TEMPLATE_NAMES = ["photobooth", "classic", "minimal"]


def test_each_template_generates(tmp_path: Path) -> None:
    game = _mini_game(tmp_path)
    for name in TEMPLATE_NAMES:
        cfg = ReportConfig(
            template=name,
            reports_dir=tmp_path / name,
            metadata_dir=tmp_path / "meta",
        )
        data = from_game_result(game, config=cfg)
        pdf = generate_game_report(data, cfg, output_path=tmp_path / f"{name}.pdf")
        result = validate_pdf(pdf)
        assert result.is_a4
        assert result.page_count == 1
