"""Persist competitive multiplayer results with round transaction helpers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from src.core.enums import (
    DifficultyLevel,
    ExpressionLabel,
    FailureReason,
    RoundResultStatus,
)
from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode
from src.recovery.session_io import SESSION_STATUS_COMPLETED, write_session_json
from src.results.multiplayer_game_result import SCHEMA_VERSION, MultiplayerGameResult
from src.results.multiplayer_player_result import MultiplayerPlayerResult
from src.results.multiplayer_round_result import MultiplayerRoundResult, PlayerRoundResult

_TRANSACTION_DIR = ".transactions"


@dataclass
class RoundTransaction:
    """Provisional round snapshot until commit or rollback."""

    session_id: UUID
    round_id: UUID
    path: Path
    committed: bool = False


class MultiplayerResultManager:
    """Writes versioned multiplayer JSON under ``storage/sessions/multiplayer/``."""

    def __init__(self, sessions_dir: Path, *, atomic_writes: bool = True) -> None:
        self._sessions_dir = sessions_dir
        self._atomic_writes = atomic_writes
        self._sessions_dir.mkdir(parents=True, exist_ok=True)
        (self._sessions_dir / _TRANSACTION_DIR).mkdir(parents=True, exist_ok=True)

    def session_path(self, session_id: UUID) -> Path:
        return self._sessions_dir / f"session_{session_id}.json"

    def save(self, result: MultiplayerGameResult) -> Path:
        path = self.session_path(result.session_id)
        payload = _to_serializable(result)
        payload["status"] = SESSION_STATUS_COMPLETED
        write_session_json(path, payload, atomic=self._atomic_writes)
        return path

    def load(self, session_id: UUID) -> MultiplayerGameResult:
        raw = json.loads(self.session_path(session_id).read_text(encoding="utf-8"))
        if raw.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {raw.get('schema_version')!r}")
        return _from_serializable(raw)

    def begin_round_transaction(
        self,
        *,
        session_id: UUID,
        round_id: UUID,
        provisional: dict[str, Any],
    ) -> RoundTransaction:
        txn_dir = self._sessions_dir / _TRANSACTION_DIR
        path = txn_dir / f"session_{session_id}_round_{round_id}.json"
        write_session_json(path, provisional, atomic=self._atomic_writes)
        return RoundTransaction(session_id=session_id, round_id=round_id, path=path)

    def commit_round_transaction(self, transaction: RoundTransaction) -> Path:
        if transaction.committed:
            return transaction.path
        transaction.committed = True
        marker = transaction.path.with_suffix(".committed")
        marker.write_text("committed", encoding="utf-8")
        return transaction.path

    def rollback_round_transaction(self, transaction: RoundTransaction) -> None:
        if transaction.path.exists():
            transaction.path.unlink(missing_ok=True)
        committed = transaction.path.with_suffix(".committed")
        committed.unlink(missing_ok=True)
        transaction.committed = False


def _to_serializable(result: MultiplayerGameResult) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "session_id": str(result.session_id),
        "game_mode": result.game_mode,
        "competition_mode": result.competition_mode.value,
        "difficulty": result.difficulty.value,
        "started_at": result.started_at.isoformat(),
        "completed_at": result.completed_at.isoformat(),
        "total_rounds": result.total_rounds,
        "completed_rounds": result.completed_rounds,
        "winner_ids": [str(wid) for wid in result.winner_ids],
        "joint_win": result.joint_win,
        "player_results": [_player_to_dict(p) for p in result.player_results],
        "round_results": [_round_to_dict(r) for r in result.round_results],
    }


def _player_to_dict(player: MultiplayerPlayerResult) -> dict[str, Any]:
    return {
        "player_id": str(player.player_id),
        "player_name": player.player_name,
        "slot_number": player.slot_number,
        "total_score": player.total_score,
        "correct_reactions": player.correct_reactions,
        "incorrect_reactions": player.incorrect_reactions,
        "timeout_count": player.timeout_count,
        "average_reaction_time": player.average_reaction_time,
        "fastest_reaction_time": player.fastest_reaction_time,
        "longest_streak": player.longest_streak,
        "lives_remaining": player.lives_remaining,
        "eliminated": player.eliminated,
        "final_rank": player.final_rank,
        "capture_consent": player.capture_consent,
    }


def _round_to_dict(rr: MultiplayerRoundResult) -> dict[str, Any]:
    return {
        "round_id": str(rr.round_id),
        "round_number": rr.round_number,
        "session_id": str(rr.session_id),
        "target_expression": rr.target_expression.value,
        "round_duration_seconds": rr.round_duration_seconds,
        "invalidated": rr.invalidated,
        "completed_at": rr.completed_at.isoformat(),
        "player_results": [_player_round_to_dict(pr) for pr in rr.player_results],
    }


def _player_round_to_dict(pr: PlayerRoundResult) -> dict[str, Any]:
    return {
        "player_id": str(pr.player_id),
        "player_name": pr.player_name,
        "slot_number": pr.slot_number,
        "detected_expression": (
            None if pr.detected_expression is None else pr.detected_expression.value
        ),
        "expression_match_score": pr.expression_match_score,
        "is_correct": pr.is_correct,
        "result_status": pr.result_status.value,
        "failure_reason": pr.failure_reason.value,
        "reaction_time_seconds": pr.reaction_time_seconds,
        "remaining_time_seconds": pr.remaining_time_seconds,
        "base_score": pr.base_score,
        "speed_bonus": pr.speed_bonus,
        "streak_bonus": pr.streak_bonus,
        "first_reaction_bonus": pr.first_reaction_bonus,
        "total_score": pr.total_score,
        "locked": pr.locked,
    }


def _from_serializable(raw: dict[str, Any]) -> MultiplayerGameResult:
    return MultiplayerGameResult(
        schema_version=raw.get("schema_version", SCHEMA_VERSION),
        session_id=UUID(raw["session_id"]),
        game_mode=raw.get("game_mode", "multiplayer"),
        competition_mode=MultiplayerCompetitionMode(raw["competition_mode"]),
        difficulty=DifficultyLevel(raw["difficulty"]),
        started_at=datetime.fromisoformat(raw["started_at"]),
        completed_at=datetime.fromisoformat(raw["completed_at"]),
        total_rounds=int(raw["total_rounds"]),
        completed_rounds=int(raw["completed_rounds"]),
        winner_ids=tuple(UUID(wid) for wid in raw.get("winner_ids", [])),
        joint_win=bool(raw.get("joint_win", False)),
        player_results=[_player_from_dict(item) for item in raw.get("player_results", [])],
        round_results=[_round_from_dict(item) for item in raw.get("round_results", [])],
    )


def _player_from_dict(raw: dict[str, Any]) -> MultiplayerPlayerResult:
    return MultiplayerPlayerResult(
        player_id=UUID(raw["player_id"]),
        player_name=raw["player_name"],
        slot_number=int(raw["slot_number"]),
        total_score=int(raw["total_score"]),
        correct_reactions=int(raw["correct_reactions"]),
        incorrect_reactions=int(raw["incorrect_reactions"]),
        timeout_count=int(raw["timeout_count"]),
        average_reaction_time=raw.get("average_reaction_time"),
        fastest_reaction_time=raw.get("fastest_reaction_time"),
        longest_streak=int(raw.get("longest_streak", 0)),
        lives_remaining=raw.get("lives_remaining"),
        eliminated=bool(raw.get("eliminated", False)),
        final_rank=raw.get("final_rank"),
        capture_consent=bool(raw.get("capture_consent", False)),
    )


def _round_from_dict(raw: dict[str, Any]) -> MultiplayerRoundResult:
    players = tuple(_player_round_from_dict(item) for item in raw.get("player_results", []))
    return MultiplayerRoundResult(
        round_id=UUID(raw["round_id"]),
        round_number=int(raw["round_number"]),
        session_id=UUID(raw["session_id"]),
        target_expression=ExpressionLabel(raw["target_expression"]),
        round_duration_seconds=float(raw["round_duration_seconds"]),
        invalidated=bool(raw.get("invalidated", False)),
        player_results=players,
        completed_at=datetime.fromisoformat(raw["completed_at"]),
    )


def _player_round_from_dict(raw: dict[str, Any]) -> PlayerRoundResult:
    detected = raw.get("detected_expression")
    return PlayerRoundResult(
        player_id=UUID(raw["player_id"]),
        player_name=raw["player_name"],
        slot_number=int(raw["slot_number"]),
        detected_expression=None if detected is None else ExpressionLabel(detected),
        expression_match_score=raw.get("expression_match_score"),
        is_correct=bool(raw["is_correct"]),
        result_status=RoundResultStatus(raw["result_status"]),
        failure_reason=FailureReason(raw.get("failure_reason", "none")),
        reaction_time_seconds=raw.get("reaction_time_seconds"),
        remaining_time_seconds=raw.get("remaining_time_seconds"),
        base_score=int(raw["base_score"]),
        speed_bonus=int(raw["speed_bonus"]),
        streak_bonus=int(raw["streak_bonus"]),
        first_reaction_bonus=int(raw.get("first_reaction_bonus", 0)),
        total_score=int(raw["total_score"]),
        locked=bool(raw.get("locked", True)),
    )
