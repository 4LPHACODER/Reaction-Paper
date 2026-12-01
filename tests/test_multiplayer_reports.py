"""Multiplayer PDF report integration tests."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from PIL import Image
from pypdf import PdfReader

from src.core.enums import (
    DifficultyLevel,
    ExpressionLabel,
    FailureReason,
    RoundResultStatus,
)
from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode
from src.reports.multiplayer_report_builder import build_multiplayer_reports
from src.reports.multiplayer_report_config import MultiplayerReportConfig
from src.reports.multiplayer_report_generator import generate_multiplayer_reports
from src.reports.report_validator import validate_pdf
from src.results.multiplayer_game_result import MultiplayerGameResult
from src.results.multiplayer_player_result import MultiplayerPlayerResult
from src.results.multiplayer_round_result import MultiplayerRoundResult, PlayerRoundResult


def _jpeg(root: Path, session_id, slot: int, rnd: int, expr: ExpressionLabel) -> Path:
    folder = root / f"session_{session_id}" / f"player_{slot:03d}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"round_{rnd:03d}_{expr.value}.jpg"
    Image.new("RGB", (80, 80), (90, 140, 200)).save(path, format="JPEG")
    return path


def _game(tmp_path: Path, *, consents: tuple[bool, bool]) -> MultiplayerGameResult:
    sid = uuid4()
    p1_id = uuid4()
    p2_id = uuid4()
    started = datetime(2025, 5, 1, 10, 0, tzinfo=UTC)
    rr_id = uuid4()
    _jpeg(tmp_path, sid, 1, 1, ExpressionLabel.SMILE)
    _jpeg(tmp_path, sid, 2, 1, ExpressionLabel.SMILE)
    pr1 = PlayerRoundResult(
        player_id=p1_id,
        player_name="Alice",
        slot_number=1,
        detected_expression=ExpressionLabel.SMILE,
        expression_match_score=0.92,
        is_correct=True,
        result_status=RoundResultStatus.CORRECT,
        failure_reason=FailureReason.NONE,
        reaction_time_seconds=0.8,
        remaining_time_seconds=4.0,
        base_score=100,
        speed_bonus=20,
        streak_bonus=0,
        first_reaction_bonus=0,
        total_score=120,
        locked=True,
    )
    pr2 = PlayerRoundResult(
        player_id=p2_id,
        player_name="Bob",
        slot_number=2,
        detected_expression=ExpressionLabel.SAD,
        expression_match_score=0.4,
        is_correct=False,
        result_status=RoundResultStatus.ABORTED,
        failure_reason=FailureReason.INCORRECT_EXPRESSION,
        reaction_time_seconds=1.2,
        remaining_time_seconds=3.0,
        base_score=0,
        speed_bonus=0,
        streak_bonus=0,
        first_reaction_bonus=0,
        total_score=0,
        locked=True,
    )
    round_result = MultiplayerRoundResult(
        round_id=rr_id,
        round_number=1,
        session_id=sid,
        target_expression=ExpressionLabel.SMILE,
        round_duration_seconds=5.0,
        invalidated=False,
        player_results=(pr1, pr2),
        completed_at=started,
    )
    players = [
        MultiplayerPlayerResult(
            player_id=p1_id,
            player_name="Alice",
            slot_number=1,
            total_score=120,
            correct_reactions=1,
            incorrect_reactions=0,
            timeout_count=0,
            average_reaction_time=0.8,
            fastest_reaction_time=0.8,
            longest_streak=1,
            lives_remaining=None,
            eliminated=False,
            final_rank=1,
            capture_consent=consents[0],
        ),
        MultiplayerPlayerResult(
            player_id=p2_id,
            player_name="Bob",
            slot_number=2,
            total_score=0,
            correct_reactions=0,
            incorrect_reactions=1,
            timeout_count=0,
            average_reaction_time=1.2,
            fastest_reaction_time=1.2,
            longest_streak=0,
            lives_remaining=None,
            eliminated=False,
            final_rank=2,
            capture_consent=consents[1],
        ),
    ]
    return MultiplayerGameResult(
        session_id=sid,
        competition_mode=MultiplayerCompetitionMode.RACE,
        difficulty=DifficultyLevel.NORMAL,
        started_at=started,
        completed_at=started,
        total_rounds=1,
        completed_rounds=1,
        winner_ids=(p1_id,),
        joint_win=False,
        player_results=players,
        round_results=[round_result],
    )


def _config(tmp_path: Path, capture_dir: Path) -> MultiplayerReportConfig:
    return MultiplayerReportConfig(
        reports_dir=tmp_path / "reports",
        capture_dir=capture_dir,
        include_rankings=True,
        include_scores=True,
        include_reaction_times=True,
        include_authorized_images=True,
    )


def test_individual_pdf_a4_with_rankings(tmp_path: Path) -> None:
    captures = tmp_path / "captures"
    game = _game(tmp_path=captures, consents=(True, True))
    cfg = _config(tmp_path, captures)
    bundle = build_multiplayer_reports(game, cfg)
    assert len(bundle.individual) == 2
    paths = generate_multiplayer_reports(game, cfg)
    assert paths.individual[1].is_file()
    val = validate_pdf(paths.individual[1])
    assert val.is_a4
    text = "".join(p.extract_text() or "" for p in PdfReader(str(paths.individual[1])).pages)
    assert "REACTION PAPER" in text
    assert "120" in text


def test_unauthorized_player_excluded_from_images(tmp_path: Path) -> None:
    captures = tmp_path / "captures"
    game = _game(tmp_path=captures, consents=(True, False))
    cfg = _config(tmp_path, captures)
    bundle = build_multiplayer_reports(game, cfg)
    bob = next(item for item in bundle.individual if item.player_name == "Bob")
    assert all(not r.image_available for r in bob.rounds)
    alice = next(item for item in bundle.individual if item.player_name == "Alice")
    assert any(r.image_available for r in alice.rounds)


def test_group_and_winner_pdfs(tmp_path: Path) -> None:
    captures = tmp_path / "captures"
    game = _game(tmp_path=captures, consents=(True, False))
    cfg = _config(tmp_path, captures)
    paths = generate_multiplayer_reports(game, cfg)
    assert paths.group is not None and paths.winner is not None
    for pdf in (paths.group, paths.winner):
        val = validate_pdf(pdf)
        assert val.is_a4
        text = "".join(p.extract_text() or "" for p in PdfReader(str(pdf)).pages)
        assert "Rankings" in text or "Rank" in text.lower() or "Score" in text
    winner_text = "".join(p.extract_text() or "" for p in PdfReader(str(paths.winner)).pages)
    assert "Alice" in winner_text
