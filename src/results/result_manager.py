"""Build and persist gameplay session results as versioned JSON."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from src.capture.reaction_moment import CaptureMomentRecord
from src.core.enums import (
    DifficultyLevel,
    ExpressionLabel,
    FailureReason,
    RoundResultStatus,
)
from src.game.difficulty import DifficultyConfig
from src.game.player import Player
from src.game.scoring import ScoringSystem
from src.recovery.session_io import SESSION_STATUS_COMPLETED, write_session_json
from src.results.game_result import GameResult
from src.results.round_result import RoundResult

SCHEMA_VERSION = "2.0"


class ResultManager:
    """Writes and loads ``GameResult`` documents under ``storage/sessions/``."""

    def __init__(self, sessions_dir: Path, *, atomic_writes: bool = True) -> None:
        self._sessions_dir = sessions_dir
        self._atomic_writes = atomic_writes
        self._sessions_dir.mkdir(parents=True, exist_ok=True)

    def session_path(self, session_id: UUID) -> Path:
        return self._sessions_dir / f"session_{session_id}.json"

    def build_game_result(
        self,
        *,
        session_id: UUID,
        player: Player,
        difficulty: DifficultyConfig,
        consent: bool,
        started_at: datetime,
        round_results: list[RoundResult],
        scoring: ScoringSystem,
        success_times: list[float],
        game_mode: str = "single_player",
    ) -> GameResult:
        completed = len(round_results)
        correct = sum(1 for r in round_results if r.result_status == RoundResultStatus.CORRECT)
        incorrect = sum(
            1
            for r in round_results
            if r.result_status == RoundResultStatus.TIMEOUT
            and r.failure_reason == FailureReason.INCORRECT_EXPRESSION
        )
        timeouts = sum(1 for r in round_results if r.result_status == RoundResultStatus.TIMEOUT)
        total_score = sum(r.total_score for r in round_results)

        fastest: float | None = None
        if success_times:
            fastest = min(success_times)

        return GameResult(
            session_id=session_id,
            player_id=player.player_id,
            player_name=player.player_name,
            game_mode=game_mode,
            difficulty=difficulty.level,
            started_at=started_at,
            completed_at=datetime.now(UTC),
            total_rounds=difficulty.total_rounds,
            completed_rounds=completed,
            correct_reactions=correct,
            incorrect_reactions=incorrect,
            timeout_count=timeouts,
            total_score=total_score,
            success_rate=ScoringSystem.success_rate_percent(correct, completed),
            average_reaction_time=ScoringSystem.average_reaction_time(success_times),
            fastest_reaction_time=fastest,
            longest_streak=scoring.longest_streak,
            capture_consent=consent,
            round_results=list(round_results),
        )

    def save(self, result: GameResult) -> Path:
        path = self.session_path(result.session_id)
        payload = _to_serializable(result)
        payload["status"] = SESSION_STATUS_COMPLETED
        write_session_json(path, payload, atomic=self._atomic_writes)
        return path

    def load(self, session_id: UUID) -> GameResult:
        path = self.session_path(session_id)
        raw = json.loads(path.read_text(encoding="utf-8"))
        if raw.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {raw.get('schema_version')!r}")
        return _from_serializable(raw)

    def null_capture_paths(self, result: GameResult) -> GameResult:
        cleared: list[RoundResult] = []
        for rr in result.round_results:
            cleared.append(
                RoundResult(
                    round_id=rr.round_id,
                    round_number=rr.round_number,
                    session_id=rr.session_id,
                    player_id=rr.player_id,
                    target_expression=rr.target_expression,
                    detected_expression=rr.detected_expression,
                    expression_match_score=rr.expression_match_score,
                    is_correct=rr.is_correct,
                    result_status=rr.result_status,
                    failure_reason=rr.failure_reason,
                    reaction_time_seconds=rr.reaction_time_seconds,
                    round_duration_seconds=rr.round_duration_seconds,
                    remaining_time_seconds=rr.remaining_time_seconds,
                    base_score=rr.base_score,
                    speed_bonus=rr.speed_bonus,
                    streak_bonus=rr.streak_bonus,
                    total_score=rr.total_score,
                    capture_path=None,
                    capture_timestamp=rr.capture_timestamp,
                    capture_moments=(),
                    completed_at=rr.completed_at,
                )
            )
        result.round_results = cleared
        return result


def _to_serializable(result: GameResult) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "session_id": str(result.session_id),
        "player_id": str(result.player_id),
        "player_name": result.player_name,
        "game_mode": result.game_mode,
        "difficulty": result.difficulty.value,
        "started_at": result.started_at.isoformat(),
        "completed_at": result.completed_at.isoformat(),
        "total_rounds": result.total_rounds,
        "completed_rounds": result.completed_rounds,
        "correct_reactions": result.correct_reactions,
        "incorrect_reactions": result.incorrect_reactions,
        "timeout_count": result.timeout_count,
        "total_score": result.total_score,
        "success_rate": result.success_rate,
        "average_reaction_time": result.average_reaction_time,
        "fastest_reaction_time": result.fastest_reaction_time,
        "longest_streak": result.longest_streak,
        "capture_consent": result.capture_consent,
        "round_results": [_round_to_dict(rr) for rr in result.round_results],
    }


def _round_to_dict(rr: RoundResult) -> dict[str, Any]:
    return {
        "round_id": str(rr.round_id),
        "round_number": rr.round_number,
        "session_id": str(rr.session_id),
        "player_id": str(rr.player_id),
        "target_expression": rr.target_expression.value,
        "detected_expression": (
            None if rr.detected_expression is None else rr.detected_expression.value
        ),
        "expression_match_score": rr.expression_match_score,
        "is_correct": rr.is_correct,
        "result_status": rr.result_status.value,
        "failure_reason": rr.failure_reason.value,
        "reaction_time_seconds": rr.reaction_time_seconds,
        "round_duration_seconds": rr.round_duration_seconds,
        "remaining_time_seconds": rr.remaining_time_seconds,
        "base_score": rr.base_score,
        "speed_bonus": rr.speed_bonus,
        "streak_bonus": rr.streak_bonus,
        "total_score": rr.total_score,
        "capture_path": None if rr.capture_path is None else str(rr.capture_path),
        "capture_timestamp": (
            None if rr.capture_timestamp is None else rr.capture_timestamp.isoformat()
        ),
        "capture_moments": [
            {
                "path": str(m.path),
                "reason": m.reason,
                "captured_at": m.captured_at.isoformat(),
                "match_score": m.match_score,
                "frame_id": m.frame_id,
                "detected_expression": m.detected_expression,
            }
            for m in rr.capture_moments
        ],
        "completed_at": rr.completed_at.isoformat(),
    }


def _from_serializable(raw: dict[str, Any]) -> GameResult:
    round_results = [_round_from_dict(item) for item in raw.get("round_results", [])]
    return GameResult(
        session_id=UUID(raw["session_id"]),
        player_id=UUID(raw["player_id"]),
        player_name=raw["player_name"],
        game_mode=raw.get("game_mode", "single_player"),
        difficulty=DifficultyLevel(raw["difficulty"]),
        started_at=datetime.fromisoformat(raw["started_at"]),
        completed_at=datetime.fromisoformat(raw["completed_at"]),
        total_rounds=int(raw["total_rounds"]),
        completed_rounds=int(raw["completed_rounds"]),
        correct_reactions=int(raw["correct_reactions"]),
        incorrect_reactions=int(raw["incorrect_reactions"]),
        timeout_count=int(raw["timeout_count"]),
        total_score=int(raw["total_score"]),
        success_rate=raw.get("success_rate"),
        average_reaction_time=raw.get("average_reaction_time"),
        fastest_reaction_time=raw.get("fastest_reaction_time"),
        longest_streak=int(raw.get("longest_streak", 0)),
        capture_consent=bool(raw.get("capture_consent", False)),
        round_results=round_results,
    )


def _round_from_dict(raw: dict[str, Any]) -> RoundResult:
    cap = raw.get("capture_path")
    cap_ts = raw.get("capture_timestamp")
    detected = raw.get("detected_expression")
    return RoundResult(
        round_id=UUID(raw["round_id"]),
        round_number=int(raw["round_number"]),
        session_id=UUID(raw["session_id"]),
        player_id=UUID(raw["player_id"]),
        target_expression=ExpressionLabel(raw["target_expression"]),
        detected_expression=None if detected is None else ExpressionLabel(detected),
        expression_match_score=raw.get("expression_match_score"),
        is_correct=bool(raw["is_correct"]),
        result_status=RoundResultStatus(raw["result_status"]),
        failure_reason=FailureReason(raw.get("failure_reason", "none")),
        reaction_time_seconds=raw.get("reaction_time_seconds"),
        round_duration_seconds=float(raw["round_duration_seconds"]),
        remaining_time_seconds=raw.get("remaining_time_seconds"),
        base_score=int(raw["base_score"]),
        speed_bonus=int(raw["speed_bonus"]),
        streak_bonus=int(raw["streak_bonus"]),
        total_score=int(raw["total_score"]),
        capture_path=None if cap is None else Path(cap),
        capture_timestamp=None if cap_ts is None else datetime.fromisoformat(cap_ts),
        capture_moments=_moments_from_raw(raw.get("capture_moments")),
        completed_at=datetime.fromisoformat(raw["completed_at"]),
    )


def _moments_from_raw(items: list[dict[str, object]] | None) -> tuple[CaptureMomentRecord, ...]:
    if not items:
        return ()
    records: list[CaptureMomentRecord] = []
    for row in items:
        path = row.get("path")
        if not path:
            continue
        captured = row.get("captured_at")
        records.append(
            CaptureMomentRecord(
                path=Path(str(path)),
                reason=str(row.get("reason", "periodic")),
                captured_at=(
                    datetime.fromisoformat(str(captured))
                    if captured is not None
                    else datetime.now(UTC)
                ),
                match_score=(
                    float(row["match_score"])
                    if row.get("match_score") is not None
                    else None
                ),
                frame_id=int(row.get("frame_id", 0)),
                detected_expression=(
                    None
                    if row.get("detected_expression") is None
                    else str(row["detected_expression"])
                ),
            )
        )
    return tuple(records)
