"""Tests for SQLite match history repository."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from src.database.match_repository import MatchRecord, MatchRepository


def _record(session_id=None, *, score: int = 400) -> MatchRecord:
    return MatchRecord(
        session_id=session_id or uuid4(),
        mode="race",
        difficulty="normal",
        completed_at=datetime(2025, 6, 1, 12, 0, tzinfo=UTC),
        player_count=3,
        winner_names=("Alice",),
        top_score=score,
        status="completed",
        session_path=None,
        report_refs_json='{"individual": {"1": "/tmp/a.pdf"}}',
    )


def test_upsert_and_get(tmp_path: Path) -> None:
    db = tmp_path / "reaction_paper.db"
    repo = MatchRepository(db)
    rec = _record()
    repo.upsert(rec)
    loaded = repo.get(rec.session_id)
    assert loaded is not None
    assert loaded.session_id == rec.session_id
    assert loaded.winner_names == ("Alice",)
    assert loaded.top_score == 400


def test_upsert_updates_existing(tmp_path: Path) -> None:
    db = tmp_path / "reaction_paper.db"
    repo = MatchRepository(db)
    sid = uuid4()
    repo.upsert(_record(sid, score=100))
    repo.upsert(_record(sid, score=900))
    loaded = repo.get(sid)
    assert loaded is not None
    assert loaded.top_score == 900


def test_list_and_delete(tmp_path: Path) -> None:
    db = tmp_path / "reaction_paper.db"
    repo = MatchRepository(db)
    a = _record()
    b = _record()
    repo.upsert(a)
    repo.upsert(b)
    rows = repo.list_matches(limit=10)
    assert len(rows) == 2
    assert repo.delete(a.session_id)
    assert repo.get(a.session_id) is None
    assert len(repo.list_matches()) == 1
