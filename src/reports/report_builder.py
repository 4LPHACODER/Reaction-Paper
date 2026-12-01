"""Map authoritative game results into report snapshots (no score recompute)."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from src.capture.moment_selector import MomentSelector
from src.capture.reaction_moment import CaptureMomentRecord
from src.reports.report_config import ReportConfig
from src.reports.report_data import (
    SCHEMA_VERSION,
    PerformanceSummary,
    ReportData,
    ReportMomentItem,
    ReportRoundItem,
)
from src.results.game_result import GameResult
from src.results.round_result import RoundResult


def _moment_items(
    rr: RoundResult, *, config: ReportConfig, capture_consent: bool
) -> tuple[ReportMomentItem, ...]:
    may_embed = config.may_embed_image(capture_consent)
    ordered = MomentSelector.chronological_with_files(rr.capture_moments)
    items: list[ReportMomentItem] = []
    for moment in ordered:
        path = Path(moment.path)
        path_ok = path.is_file()
        items.append(
            ReportMomentItem(
                round_number=rr.round_number,
                target_expression=rr.target_expression.value,
                image_path=path if may_embed and path_ok else None,
                image_available=may_embed and path_ok,
                reason=(
                    moment.reason
                    if isinstance(moment, CaptureMomentRecord)
                    else moment.reason.value
                ),
                captured_at=moment.captured_at,
                match_score=moment.match_score,
            )
        )
    return tuple(items)


def _round_item(rr: RoundResult, *, config: ReportConfig, capture_consent: bool) -> ReportRoundItem:
    path = rr.capture_path
    if rr.capture_moments:
        pick = MomentSelector.representative_path(
            rr.capture_moments,
            result_status=rr.result_status,
        )
        if pick is not None:
            path = pick
    may_embed = config.may_embed_image(capture_consent)
    path_ok = path is not None and path.is_file()
    image_available = may_embed and path_ok
    return ReportRoundItem(
        round_id=rr.round_id,
        round_number=rr.round_number,
        target_expression=rr.target_expression.value,
        detected_expression=(
            rr.detected_expression.value if rr.detected_expression is not None else None
        ),
        expression_match_score=rr.expression_match_score,
        is_correct=rr.is_correct,
        result_status=rr.result_status.value,
        failure_reason=rr.failure_reason.value,
        reaction_time_seconds=rr.reaction_time_seconds,
        round_duration_seconds=rr.round_duration_seconds,
        base_score=rr.base_score,
        speed_bonus=rr.speed_bonus,
        streak_bonus=rr.streak_bonus,
        total_score=rr.total_score,
        image_path=path if image_available else None,
        image_available=image_available,
        completed_at=rr.completed_at,
    )


def from_round_result(
    rr: RoundResult,
    *,
    config: ReportConfig,
    player_name: str,
    game_mode: str,
    difficulty: str,
    started_at,
    capture_consent: bool,
) -> ReportData:
    item = _round_item(rr, config=config, capture_consent=capture_consent)
    summary = PerformanceSummary(
        total_score=rr.total_score,
        success_rate=100.0 if rr.is_correct else 0.0,
        correct_reactions=1 if rr.is_correct else 0,
        incorrect_reactions=0
        if rr.is_correct
        else (0 if rr.result_status.value == "timeout" else 1),
        timeout_count=1 if rr.result_status.value == "timeout" else 0,
        average_reaction_time=rr.reaction_time_seconds,
        fastest_reaction_time=rr.reaction_time_seconds,
        longest_streak=1 if rr.is_correct else 0,
        completed_rounds=1,
        total_rounds=1,
    )
    return ReportData(
        schema_version=SCHEMA_VERSION,
        report_id=uuid4(),
        report_kind="round",
        session_id=rr.session_id,
        player_id=rr.player_id,
        player_name=player_name,
        game_mode=game_mode,
        difficulty=difficulty,
        started_at=started_at,
        completed_at=rr.completed_at,
        capture_consent=capture_consent,
        summary=summary,
        rounds=(item,),
        focus_round_number=rr.round_number,
    )


def from_game_result(game: GameResult, *, config: ReportConfig) -> ReportData:
    rounds = tuple(
        _round_item(rr, config=config, capture_consent=game.capture_consent)
        for rr in game.round_results
    )
    moments: list[ReportMomentItem] = []
    for rr in game.round_results:
        moments.extend(
            _moment_items(rr, config=config, capture_consent=game.capture_consent)
        )
    moments.sort(key=lambda m: (m.round_number, m.captured_at, m.reason))
    summary = PerformanceSummary(
        total_score=game.total_score,
        success_rate=game.success_rate,
        correct_reactions=game.correct_reactions,
        incorrect_reactions=game.incorrect_reactions,
        timeout_count=game.timeout_count,
        average_reaction_time=game.average_reaction_time,
        fastest_reaction_time=game.fastest_reaction_time,
        longest_streak=game.longest_streak,
        completed_rounds=game.completed_rounds,
        total_rounds=game.total_rounds,
    )
    return ReportData(
        schema_version=SCHEMA_VERSION,
        report_id=uuid4(),
        report_kind="game",
        session_id=game.session_id,
        player_id=game.player_id,
        player_name=game.player_name,
        game_mode=game.game_mode,
        difficulty=game.difficulty.value,
        started_at=game.started_at,
        completed_at=game.completed_at,
        capture_consent=game.capture_consent,
        summary=summary,
        rounds=rounds,
        focus_round_number=None,
        moments=tuple(moments),
    )
