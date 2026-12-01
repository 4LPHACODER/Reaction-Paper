"""Map ``MultiplayerGameResult`` into multiplayer PDF report payloads."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from src.capture.multiplayer_capture import round_capture_filename
from src.core.enums import ExpressionLabel, RoundResultStatus
from src.reports.multiplayer_report_config import MultiplayerReportConfig
from src.results.multiplayer_game_result import MultiplayerGameResult
from src.results.multiplayer_player_result import MultiplayerPlayerResult
from src.results.multiplayer_round_result import MultiplayerRoundResult, PlayerRoundResult

SCHEMA_VERSION = "5.0"


@dataclass(frozen=True)
class MultiplayerReportRoundItem:
    round_id: UUID
    round_number: int
    player_id: UUID
    player_name: str
    slot_number: int
    target_expression: str
    detected_expression: str | None
    result_status: str
    is_correct: bool
    reaction_time_seconds: float | None
    total_score: int
    image_path: Path | None
    image_available: bool
    completed_at: datetime


@dataclass(frozen=True)
class MultiplayerRankingRow:
    player_id: UUID
    player_name: str
    slot_number: int
    rank: int | None
    total_score: int
    correct_reactions: int
    average_reaction_time: float | None


@dataclass(frozen=True)
class MultiplayerIndividualReportData:
    schema_version: str
    report_id: UUID
    session_id: UUID
    player_id: UUID
    player_name: str
    slot_number: int
    capture_consent: bool
    competition_mode: str
    difficulty: str
    started_at: datetime
    completed_at: datetime
    rounds: tuple[MultiplayerReportRoundItem, ...]
    ranking: MultiplayerRankingRow | None = None


@dataclass(frozen=True)
class MultiplayerGroupReportData:
    schema_version: str
    report_id: UUID
    session_id: UUID
    competition_mode: str
    difficulty: str
    started_at: datetime
    completed_at: datetime
    players: tuple[MultiplayerRankingRow, ...]
    rounds: tuple[MultiplayerReportRoundItem, ...]


@dataclass(frozen=True)
class MultiplayerWinnerReportData:
    schema_version: str
    report_id: UUID
    session_id: UUID
    competition_mode: str
    difficulty: str
    started_at: datetime
    completed_at: datetime
    winner_names: tuple[str, ...]
    joint_win: bool
    rankings: tuple[MultiplayerRankingRow, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class MultiplayerReportBundle:
    """All report snapshots for one completed match."""

    individual: tuple[MultiplayerIndividualReportData, ...]
    group: MultiplayerGroupReportData | None
    winner: MultiplayerWinnerReportData | None


def committed_capture_path(
    *,
    capture_dir: Path,
    session_id: UUID,
    slot_number: int,
    round_number: int,
    target_expression: str,
) -> Path:
    expr = ExpressionLabel(target_expression)
    filename = round_capture_filename(round_number, expr)
    return capture_dir / f"session_{session_id}" / f"player_{slot_number:03d}" / filename


def _resolve_image(
    *,
    session_id: UUID,
    config: MultiplayerReportConfig,
    slot_number: int,
    round_number: int,
    target_expression: str,
    capture_consent: bool,
) -> tuple[Path | None, bool]:
    path = committed_capture_path(
        capture_dir=config.capture_dir,
        session_id=session_id,
        slot_number=slot_number,
        round_number=round_number,
        target_expression=target_expression,
    )
    may_embed = config.may_embed_image(capture_consent)
    if may_embed and path.is_file():
        return path, True
    return None, False


def _player_round_item(
    pr: PlayerRoundResult,
    rr: MultiplayerRoundResult,
    *,
    config: MultiplayerReportConfig,
    capture_consent: bool,
) -> MultiplayerReportRoundItem:
    target = rr.target_expression.value
    detected = None if pr.detected_expression is None else pr.detected_expression.value
    image_path, image_available = _resolve_image(
        session_id=rr.session_id,
        config=config,
        slot_number=pr.slot_number,
        round_number=rr.round_number,
        target_expression=target,
        capture_consent=capture_consent,
    )
    return MultiplayerReportRoundItem(
        round_id=rr.round_id,
        round_number=rr.round_number,
        player_id=pr.player_id,
        player_name=pr.player_name,
        slot_number=pr.slot_number,
        target_expression=target,
        detected_expression=detected,
        result_status=pr.result_status.value,
        is_correct=pr.is_correct,
        reaction_time_seconds=pr.reaction_time_seconds,
        total_score=pr.total_score,
        image_path=image_path,
        image_available=image_available,
        completed_at=rr.completed_at,
    )


def _consent_map(players: list[MultiplayerPlayerResult]) -> dict[UUID, bool]:
    return {p.player_id: p.capture_consent for p in players}


def _consent_by_slot(players: list[MultiplayerPlayerResult]) -> dict[int, bool]:
    return {p.slot_number: p.capture_consent for p in players}


def _ranking_row(player: MultiplayerPlayerResult) -> MultiplayerRankingRow:
    return MultiplayerRankingRow(
        player_id=player.player_id,
        player_name=player.player_name,
        slot_number=player.slot_number,
        rank=player.final_rank,
        total_score=player.total_score,
        correct_reactions=player.correct_reactions,
        average_reaction_time=player.average_reaction_time,
    )


def _sort_rankings(players: list[MultiplayerPlayerResult]) -> tuple[MultiplayerRankingRow, ...]:
    rows = [_ranking_row(p) for p in players]
    return tuple(sorted(rows, key=lambda r: (r.rank if r.rank is not None else 999, r.slot_number)))


def build_multiplayer_reports(
    result: MultiplayerGameResult,
    config: MultiplayerReportConfig,
) -> MultiplayerReportBundle:
    consents = _consent_map(result.player_results)
    slot_consents = _consent_by_slot(result.player_results)
    valid_rounds = [rr for rr in result.round_results if not rr.invalidated]

    def rounds_for_player(player_id: UUID) -> tuple[MultiplayerReportRoundItem, ...]:
        items: list[MultiplayerReportRoundItem] = []
        consent = consents.get(player_id, False)
        for rr in valid_rounds:
            pr = next((p for p in rr.player_results if p.player_id == player_id), None)
            if pr is None:
                continue
            items.append(_player_round_item(pr, rr, config=config, capture_consent=consent))
        return tuple(items)

    individuals: list[MultiplayerIndividualReportData] = []
    if config.individual_reports:
        for player in result.player_results:
            individuals.append(
                MultiplayerIndividualReportData(
                    schema_version=SCHEMA_VERSION,
                    report_id=uuid4(),
                    session_id=result.session_id,
                    player_id=player.player_id,
                    player_name=player.player_name,
                    slot_number=player.slot_number,
                    capture_consent=player.capture_consent,
                    competition_mode=result.competition_mode.value,
                    difficulty=result.difficulty.value,
                    started_at=result.started_at,
                    completed_at=result.completed_at,
                    rounds=rounds_for_player(player.player_id),
                    ranking=_ranking_row(player),
                )
            )

    group: MultiplayerGroupReportData | None = None
    if config.group_report:
        group_round_items: list[MultiplayerReportRoundItem] = []
        for rr in valid_rounds:
            for pr in rr.player_results:
                consent = slot_consents.get(pr.slot_number, False)
                group_round_items.append(
                    _player_round_item(pr, rr, config=config, capture_consent=consent)
                )
        group = MultiplayerGroupReportData(
            schema_version=SCHEMA_VERSION,
            report_id=uuid4(),
            session_id=result.session_id,
            competition_mode=result.competition_mode.value,
            difficulty=result.difficulty.value,
            started_at=result.started_at,
            completed_at=result.completed_at,
            players=_sort_rankings(result.player_results),
            rounds=tuple(group_round_items),
        )

    winner: MultiplayerWinnerReportData | None = None
    if config.winner_summary:
        id_to_name = {p.player_id: p.player_name for p in result.player_results}
        winner_names = tuple(id_to_name[wid] for wid in result.winner_ids if wid in id_to_name)
        winner = MultiplayerWinnerReportData(
            schema_version=SCHEMA_VERSION,
            report_id=uuid4(),
            session_id=result.session_id,
            competition_mode=result.competition_mode.value,
            difficulty=result.difficulty.value,
            started_at=result.started_at,
            completed_at=result.completed_at,
            winner_names=winner_names,
            joint_win=result.joint_win,
            rankings=_sort_rankings(result.player_results),
        )

    return MultiplayerReportBundle(individual=tuple(individuals), group=group, winner=winner)


def outcome_from_round(pr: PlayerRoundResult) -> str:
    if pr.result_status == RoundResultStatus.TIMEOUT:
        return "timeout"
    if pr.is_correct:
        return "success"
    return "failed"


def to_report_round_item(item: MultiplayerReportRoundItem):
    """Adapt multiplayer round rows for shared photobooth photo cards."""
    from src.reports.report_data import ReportRoundItem

    return ReportRoundItem(
        round_id=item.round_id,
        round_number=item.round_number,
        target_expression=item.target_expression,
        detected_expression=item.detected_expression,
        expression_match_score=None,
        is_correct=item.is_correct,
        result_status=item.result_status,
        failure_reason="none",
        reaction_time_seconds=item.reaction_time_seconds,
        round_duration_seconds=0.0,
        base_score=item.total_score,
        speed_bonus=0,
        streak_bonus=0,
        total_score=item.total_score,
        image_path=item.image_path,
        image_available=item.image_available,
        completed_at=item.completed_at,
    )


def individual_as_report_data(data: MultiplayerIndividualReportData):
    """Bridge individual multiplayer data to single-player ``ReportData``."""
    from src.reports.report_data import PerformanceSummary, ReportData

    rounds = tuple(to_report_round_item(r) for r in data.rounds)
    correct = sum(1 for r in data.rounds if r.is_correct)
    timeouts = sum(1 for r in data.rounds if r.result_status == "timeout")
    incorrect = len(data.rounds) - correct - timeouts
    total = (
        data.ranking.total_score
        if data.ranking is not None
        else sum(r.total_score for r in data.rounds)
    )
    completed = len(data.rounds)
    rt_values = [
        r.reaction_time_seconds for r in data.rounds if r.reaction_time_seconds is not None
    ]
    avg_rt = sum(rt_values) / len(rt_values) if rt_values else None
    fastest = min(rt_values) if rt_values else None
    summary = PerformanceSummary(
        total_score=total,
        success_rate=(100.0 * correct / completed) if completed else None,
        correct_reactions=correct,
        incorrect_reactions=incorrect,
        timeout_count=timeouts,
        average_reaction_time=avg_rt,
        fastest_reaction_time=fastest,
        longest_streak=0,
        completed_rounds=completed,
        total_rounds=completed,
    )
    return ReportData(
        schema_version=SCHEMA_VERSION,
        report_id=data.report_id,
        report_kind="game",
        session_id=data.session_id,
        player_id=data.player_id,
        player_name=data.player_name,
        game_mode=f"multiplayer_{data.competition_mode}",
        difficulty=data.difficulty,
        started_at=data.started_at,
        completed_at=data.completed_at,
        capture_consent=data.capture_consent,
        summary=summary,
        rounds=rounds,
        focus_round_number=None,
    )
