"""Report repository persistence tests."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from src.core.enums import DifficultyLevel, ExpressionLabel, FailureReason, RoundResultStatus
from src.reports.report_builder import from_game_result
from src.reports.report_config import ReportConfig
from src.reports.report_repository import ReportRepository
from src.results.game_result import GameResult
from src.results.round_result import RoundResult


def _pdf(path: Path) -> Path:
    c = Canvas(str(path), pagesize=A4)
    c.drawString(50, 750, "repo test")
    c.save()
    return path


def _game(tmp_path: Path) -> GameResult:
    sid = uuid4()
    img = tmp_path / "cap.jpg"
    Image.new("RGB", (30, 30), (255, 0, 0)).save(img, format="JPEG")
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
        base_score=10,
        speed_bonus=0,
        streak_bonus=0,
        total_score=10,
        capture_path=img,
        capture_timestamp=datetime.now(UTC),
        completed_at=datetime.now(UTC),
    )
    return GameResult(
        session_id=sid,
        player_id=rr.player_id,
        player_name="Repo",
        game_mode="single_player",
        difficulty=DifficultyLevel.NORMAL,
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        total_rounds=1,
        completed_rounds=1,
        correct_reactions=1,
        incorrect_reactions=0,
        timeout_count=0,
        total_score=10,
        success_rate=100.0,
        average_reaction_time=1.0,
        fastest_reaction_time=1.0,
        longest_streak=1,
        capture_consent=True,
        round_results=[rr],
    )


def test_atomic_save_and_metadata(tmp_path: Path) -> None:
    reports = tmp_path / "reports"
    meta = tmp_path / "metadata"
    repo = ReportRepository(reports, meta)
    data = from_game_result(_game(tmp_path), config=ReportConfig())
    src = _pdf(tmp_path / "source.pdf")
    managed = repo.save_pdf(src, data, kind="game")
    assert managed.is_file()
    meta_file = meta / f"report_{data.report_id}.json"
    assert meta_file.is_file()
    listed = repo.list_session_reports(data.session_id)
    assert managed in listed


def test_delete_session_reports(tmp_path: Path) -> None:
    reports = tmp_path / "reports"
    meta = tmp_path / "metadata"
    repo = ReportRepository(reports, meta)
    data = from_game_result(_game(tmp_path), config=ReportConfig())
    src = _pdf(tmp_path / "source.pdf")
    repo.save_pdf(src, data, kind="game")
    removed = repo.delete_session_reports(data.session_id)
    assert removed >= 1
    assert repo.list_session_reports(data.session_id) == []
