"""Privacy: no embedded face bytes without consent."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from PIL import Image
from pypdf import PdfReader

from src.core.enums import DifficultyLevel, ExpressionLabel, FailureReason, RoundResultStatus
from src.reports.pdf_generator import generate_game_report
from src.reports.report_builder import from_game_result
from src.reports.report_config import ReportConfig
from src.results.game_result import GameResult
from src.results.round_result import RoundResult


def test_no_consent_uses_placeholder_text(tmp_path: Path) -> None:
    img = tmp_path / "secret.jpg"
    Image.new("RGB", (200, 200), (255, 0, 0)).save(img, format="JPEG")
    sid = uuid4()
    rr = RoundResult(
        round_id=uuid4(),
        round_number=1,
        session_id=sid,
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
        speed_bonus=0,
        streak_bonus=0,
        total_score=100,
        capture_path=img,
        capture_timestamp=datetime.now(UTC),
        completed_at=datetime.now(UTC),
    )
    game = GameResult(
        session_id=sid,
        player_id=rr.player_id,
        player_name="Private",
        game_mode="single_player",
        difficulty=DifficultyLevel.NORMAL,
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        total_rounds=1,
        completed_rounds=1,
        correct_reactions=1,
        incorrect_reactions=0,
        timeout_count=0,
        total_score=100,
        success_rate=100.0,
        average_reaction_time=1.0,
        fastest_reaction_time=1.0,
        longest_streak=1,
        capture_consent=False,
        round_results=[rr],
    )
    cfg = ReportConfig(reports_dir=tmp_path / "r", metadata_dir=tmp_path / "m")
    data = from_game_result(game, config=cfg)
    pdf = generate_game_report(data, cfg, output_path=tmp_path / "private.pdf")
    text = "".join(page.extract_text() or "" for page in PdfReader(str(pdf)).pages)
    assert "PHOTO CAPTURE NOT AUTHORIZED" in text
    assert data.rounds[0].image_available is False
