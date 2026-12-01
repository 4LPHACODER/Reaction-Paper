"""Session recovery: detect incomplete JSON and abandon without scoring."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from src.recovery.session_recovery import (
    SESSION_STATUS_ABANDONED,
    SESSION_STATUS_COMPLETED,
    SESSION_STATUS_IN_PROGRESS,
    abandon_session,
    list_recoverable_sessions,
)
from src.recovery.storage_recovery import cleanup_managed_temp, ensure_storage_dirs
from src.results.result_manager import SCHEMA_VERSION


def _write_session(path: Path, *, status: str | None, session_id: str | None = None) -> None:
    sid = session_id or str(uuid4())
    payload: dict = {
        "schema_version": SCHEMA_VERSION,
        "session_id": sid,
        "player_name": "Test",
        "game_mode": "single_player",
    }
    if status is not None:
        payload["status"] = status
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_list_recoverable_filters_completed_and_legacy(tmp_path: Path) -> None:
    single = tmp_path / "single"
    single.mkdir()
    sid_inc = str(uuid4())
    _write_session(
        single / f"session_{sid_inc}.json",
        status=SESSION_STATUS_IN_PROGRESS,
        session_id=sid_inc,
    )
    _write_session(single / f"session_{uuid4()}.json", status=SESSION_STATUS_COMPLETED)
    legacy = single / f"session_{uuid4()}.json"
    _write_session(legacy, status=None)

    recoverable = list_recoverable_sessions(single)
    assert len(recoverable) == 1
    assert recoverable[0].session_id == sid_inc


def test_abandon_marks_status_without_completing(tmp_path: Path) -> None:
    root = tmp_path / "sessions"
    root.mkdir()
    path = root / f"session_{uuid4()}.json"
    _write_session(path, status=SESSION_STATUS_IN_PROGRESS)

    abandon_session(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["status"] == SESSION_STATUS_ABANDONED
    assert "total_score" not in data
    assert list_recoverable_sessions(root) == []


def test_tmp_file_incomplete_detected(tmp_path: Path) -> None:
    root = tmp_path / "mp"
    root.mkdir()
    sid = str(uuid4())
    tmp_path = root / f"session_{sid}.json.tmp"
    _write_session(tmp_path, status="incomplete")

    items = list_recoverable_sessions(root)
    assert len(items) == 1
    assert items[0].path.name.endswith(".json.tmp")


def test_storage_helpers(tmp_path: Path) -> None:
    session = tmp_path / "sessions"
    mp = tmp_path / "mp"
    temp = tmp_path / "temp"
    ensure_storage_dirs(
        session_dir=session,
        multiplayer_session_dir=mp,
        pdf_temp_dir=temp,
    )
    assert session.is_dir()
    assert (mp / ".transactions").is_dir()
    stale = temp / "orphan.tmp"
    stale.write_text("x", encoding="utf-8")
    removed = cleanup_managed_temp(temp, managed_root=temp, max_age_seconds=None)
    assert removed == 1
    assert not stale.exists()