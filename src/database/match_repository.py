"""CRUD for competitive multiplayer match history."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import UUID

from src.database.database import connect, ensure_dir


@dataclass(frozen=True)
class MatchRecord:
    session_id: UUID
    mode: str
    difficulty: str
    completed_at: datetime
    player_count: int
    winner_names: tuple[str, ...]
    top_score: int
    status: str
    session_path: Path | None = None
    report_refs_json: str = "{}"

    @property
    def report_refs(self) -> dict[str, object]:
        try:
            raw = json.loads(self.report_refs_json)
        except json.JSONDecodeError:
            return {}
        return raw if isinstance(raw, dict) else {}


class MatchRepository:
    def __init__(
        self,
        db_path: Path,
        *,
        enable_database_integrity_check: bool = False,
    ) -> None:
        self._db_path = ensure_dir(db_path)
        self._enable_database_integrity_check = enable_database_integrity_check

    def _conn(self) -> sqlite3.Connection:
        return connect(
            self._db_path,
            run_integrity_check=self._enable_database_integrity_check,
        )

    def upsert(self, record: MatchRecord) -> None:
        winners = json.dumps(list(record.winner_names))
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO matches (
                    session_id, mode, difficulty, completed_at, player_count,
                    winner_names, top_score, status, session_path, report_refs_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    mode = excluded.mode,
                    difficulty = excluded.difficulty,
                    completed_at = excluded.completed_at,
                    player_count = excluded.player_count,
                    winner_names = excluded.winner_names,
                    top_score = excluded.top_score,
                    status = excluded.status,
                    session_path = excluded.session_path,
                    report_refs_json = excluded.report_refs_json
                """,
                (
                    str(record.session_id),
                    record.mode,
                    record.difficulty,
                    record.completed_at.isoformat(),
                    record.player_count,
                    winners,
                    record.top_score,
                    record.status,
                    str(record.session_path) if record.session_path is not None else None,
                    record.report_refs_json,
                ),
            )
            conn.commit()

    def get(self, session_id: UUID) -> MatchRecord | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM matches WHERE session_id = ?",
                (str(session_id),),
            ).fetchone()
        if row is None:
            return None
        return _row_to_record(row)

    def list_matches(self, *, limit: int = 50, offset: int = 0) -> list[MatchRecord]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM matches
                ORDER BY completed_at DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
        return [_row_to_record(row) for row in rows]

    def delete(self, session_id: UUID) -> bool:
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM matches WHERE session_id = ?",
                (str(session_id),),
            )
            conn.commit()
            return cur.rowcount > 0


def _row_to_record(row: sqlite3.Row) -> MatchRecord:
    winners_raw = row["winner_names"]
    try:
        parsed = json.loads(winners_raw)
        winners = tuple(parsed) if isinstance(parsed, list) else (str(parsed),)
    except (json.JSONDecodeError, TypeError):
        winners = (str(winners_raw),)
    session_path = row["session_path"]
    return MatchRecord(
        session_id=UUID(row["session_id"]),
        mode=row["mode"],
        difficulty=row["difficulty"],
        completed_at=datetime.fromisoformat(row["completed_at"]),
        player_count=int(row["player_count"]),
        winner_names=winners,
        top_score=int(row["top_score"]),
        status=row["status"],
        session_path=Path(session_path) if session_path else None,
        report_refs_json=row["report_refs_json"] or "{}",
    )


def record_from_game_result(
    result,
    *,
    session_path: Path | None,
    report_refs_json: str,
    status: str = "completed",
) -> MatchRecord:
    """Build a ``MatchRecord`` from ``MultiplayerGameResult``."""
    from src.results.multiplayer_game_result import MultiplayerGameResult

    if not isinstance(result, MultiplayerGameResult):
        raise TypeError("expected MultiplayerGameResult")
    id_to_name = {p.player_id: p.player_name for p in result.player_results}
    winner_names = tuple(id_to_name[wid] for wid in result.winner_ids if wid in id_to_name)
    top_score = max((p.total_score for p in result.player_results), default=0)
    return MatchRecord(
        session_id=result.session_id,
        mode=result.competition_mode.value,
        difficulty=result.difficulty.value,
        completed_at=result.completed_at,
        player_count=len(result.player_results),
        winner_names=winner_names,
        top_score=top_score,
        status=status,
        session_path=session_path,
        report_refs_json=report_refs_json,
    )
