"""PDF generation integration tests."""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from PIL import Image
from pypdf import PdfReader

from src.capture.reaction_moment import CaptureMomentRecord, CaptureReason
from src.core.enums import DifficultyLevel, ExpressionLabel, FailureReason, RoundResultStatus
from src.reports.pdf_generator import generate_game_report, generate_round_report
from src.reports.report_builder import from_game_result, from_round_result
from src.reports.report_config import ReportConfig
from src.reports.report_validator import validate_pdf
from src.results.game_result import GameResult
from src.results.round_result import RoundResult


def _jpeg(tmp_path: Path, name: str) -> Path:
    p = tmp_path / name
    Image.new("RGB", (100, 100), (120, 180, 220)).save(p, format="JPEG")
    return p


def _game(tmp_path: Path, n: int, *, consent: bool = True) -> GameResult:
    sid = uuid4()
    pid = uuid4()
    started = datetime.now(UTC)
    rounds: list[RoundResult] = []
    for i in range(n):
        rounds.append(
            RoundResult(
                round_id=uuid4(),
                round_number=i + 1,
                session_id=sid,
                player_id=pid,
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
                capture_path=_jpeg(tmp_path, f"r{i}.jpg"),
                capture_timestamp=started,
                completed_at=started,
            )
        )
    return GameResult(
        session_id=sid,
        player_id=pid,
        player_name="Player",
        game_mode="single_player",
        difficulty=DifficultyLevel.NORMAL,
        started_at=started,
        completed_at=started,
        total_rounds=n,
        completed_rounds=n,
        correct_reactions=n,
        incorrect_reactions=0,
        timeout_count=0,
        total_score=100 * n,
        success_rate=100.0,
        average_reaction_time=1.0,
        fastest_reaction_time=1.0,
        longest_streak=n,
        capture_consent=consent,
        round_results=rounds,
    )


def test_round_pdf_a4_with_branding(tmp_path: Path) -> None:
    cfg = ReportConfig(reports_dir=tmp_path / "reports", metadata_dir=tmp_path / "meta")
    game = _game(tmp_path, 1)
    rr = game.round_results[0]
    data = from_round_result(
        rr,
        config=cfg,
        player_name=game.player_name,
        game_mode=game.game_mode,
        difficulty=game.difficulty.value,
        started_at=game.started_at,
        capture_consent=True,
    )
    out = generate_round_report(data, cfg, output_path=tmp_path / "round.pdf")
    val = validate_pdf(out)
    assert val.is_a4
    assert val.is_readable
    assert val.page_count == 1
    text = "".join(p.extract_text() or "" for p in PdfReader(str(out)).pages)
    assert "REACTION PAPER" in text


def test_reaction_sequence_layout_smoke(tmp_path: Path) -> None:
    cfg = ReportConfig(
        reports_dir=tmp_path / "reports",
        metadata_dir=tmp_path / "meta",
        reaction_layout="reaction_sequence",
    )
    game = _game(tmp_path, 2)
    enriched: list[RoundResult] = []
    for rr in game.round_results:
        enriched.append(
            dataclasses.replace(
                rr,
                capture_moments=(
                    CaptureMomentRecord(
                        path=rr.capture_path,
                        reason=CaptureReason.PERIODIC.value,
                        captured_at=rr.completed_at,
                        match_score=rr.expression_match_score,
                        frame_id=1,
                    ),
                ),
            )
        )
    game.round_results = enriched
    data = from_game_result(game, config=cfg)
    out = generate_game_report(data, cfg, output_path=tmp_path / "sequence.pdf")
    val = validate_pdf(out)
    assert val.is_a4
    assert val.is_readable
    assert val.page_count >= 1


@pytest.mark.parametrize("rounds,expected_pages", [(4, 1), (8, 2), (12, 3)])
def test_game_pdf_page_counts(tmp_path: Path, rounds: int, expected_pages: int) -> None:
    cfg = ReportConfig(reports_dir=tmp_path / "reports", metadata_dir=tmp_path / "meta")
    game = _game(tmp_path, rounds)
    data = from_game_result(game, config=cfg)
    out = generate_game_report(data, cfg, output_path=tmp_path / f"g_{rounds}.pdf")
    val = validate_pdf(out)
    assert val.is_a4
    assert val.page_count == expected_pages
    text = "".join(p.extract_text() or "" for p in PdfReader(str(out)).pages)
    assert "REACTION PAPER" in text
