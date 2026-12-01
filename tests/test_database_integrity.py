"""Database integrity check and migration index coverage."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from src.database.database import connect
from src.database.match_repository import MatchRecord, MatchRepository
from src.database.migrations import SCHEMA_VERSION
from src.recovery.database_recovery import check_database, check_integrity


def test_integrity_check_ok_on_fresh_db(tmp_path: Path) -> None:
    db = tmp_path / "hist.db"
    with connect(db) as conn:
        result = check_integrity(conn)
    assert result.ok
    assert result.integrity_message.lower() == "ok"


def test_check_database_read_only(tmp_path: Path) -> None:
    db = tmp_path / "ro.db"
    with connect(db) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS t (id INTEGER PRIMARY KEY)",
        )
        conn.commit()
    assert check_database(db).ok


def test_match_repository_runs_integrity_once(tmp_path: Path, caplog) -> None:
    db = tmp_path / "matches.db"
    repo = MatchRepository(db, enable_database_integrity_check=True)
    rec = MatchRecord(
        session_id=uuid4(),
        mode="race",
        difficulty="easy",
        completed_at=datetime.now(UTC),
        player_count=2,
        winner_names=("A",),
        top_score=10,
        status="completed",
    )
    with caplog.at_level("WARNING"):
        repo.upsert(rec)
        repo.upsert(rec)
    assert not any("integrity check failed" in m for m in caplog.messages)


def test_migration_adds_completed_at_index(tmp_path: Path) -> None:
    db = tmp_path / "mig.db"
    with connect(db) as conn:
        version = conn.execute("SELECT version FROM schema_version").fetchone()
        assert version is not None
        assert int(version[0]) == SCHEMA_VERSION
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='matches'",
        ).fetchall()
    names = {str(r[0]) for r in rows}
    assert "idx_matches_completed_at" in names