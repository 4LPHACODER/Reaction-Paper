"""Detect and abandon incomplete on-disk session JSON (never auto-complete)."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.recovery.session_io import (
    SESSION_STATUS_ABANDONED,
    SESSION_STATUS_COMPLETED,
    SESSION_STATUS_IN_PROGRESS,
    SESSION_STATUS_INCOMPLETE,
    write_session_json,
)

_RECOVERABLE_STATUSES = frozenset({SESSION_STATUS_IN_PROGRESS, SESSION_STATUS_INCOMPLETE})


@dataclass(frozen=True)
class RecoverableSession:
    """Metadata for a session file that was not finished cleanly."""

    path: Path
    session_id: str
    status: str
    game_mode: str


def _game_mode_from_payload(payload: dict[str, Any]) -> str:
    mode = payload.get("game_mode")
    if isinstance(mode, str) and mode:
        return mode
    if payload.get("competition_mode"):
        return "multiplayer"
    return "single_player"


def _is_recoverable_payload(payload: dict[str, Any]) -> bool:
    status = payload.get("status")
    if status in _RECOVERABLE_STATUSES:
        return True
    if status in (SESSION_STATUS_COMPLETED, SESSION_STATUS_ABANDONED, None):
        return False
    return False


def _read_payload(path: Path) -> dict[str, Any] | None:
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    if "session_id" not in data:
        return None
    return data


def _session_candidates(root: Path) -> Iterable[Path]:
    if not root.is_dir():
        return ()
    paths: list[Path] = []
    paths.extend(root.glob("session_*.json"))
    paths.extend(root.glob("session_*.json.tmp"))
    txn = root / ".transactions"
    if txn.is_dir():
        paths.extend(txn.glob("session_*.json"))
        paths.extend(txn.glob("session_*.json.tmp"))
    return paths


def list_recoverable_sessions(
    *session_roots: Path,
) -> list[RecoverableSession]:
    """Return incomplete sessions under the given storage roots (deduped by path)."""
    seen: set[Path] = set()
    out: list[RecoverableSession] = []
    for root in session_roots:
        for path in _session_candidates(root):
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            payload = _read_payload(path)
            if payload is None or not _is_recoverable_payload(payload):
                continue
            sid = str(payload["session_id"])
            out.append(
                RecoverableSession(
                    path=path,
                    session_id=sid,
                    status=str(payload.get("status")),
                    game_mode=_game_mode_from_payload(payload),
                )
            )
    out.sort(key=lambda item: item.path.name)
    return out


def abandon_session(
    path: Path,
    *,
    atomic: bool = True,
) -> Path:
    """Mark a session document as abandoned without inferring winners or scores."""
    payload = _read_payload(path)
    if payload is None:
        raise ValueError(f"Cannot abandon unreadable session file: {path}")
    payload["status"] = SESSION_STATUS_ABANDONED
    write_session_json(path, payload, atomic=atomic)
    return path