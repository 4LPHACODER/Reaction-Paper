"""SQLite integrity helpers for match history."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class IntegrityResult:
    ok: bool
    integrity_message: str
    foreign_key_violations: tuple[str, ...] = ()


def check_integrity(conn: sqlite3.Connection) -> IntegrityResult:
    """Run ``PRAGMA integrity_check`` and optional ``foreign_key_check``."""
    row = conn.execute("PRAGMA integrity_check").fetchone()
    integrity_msg = "ok" if row is None else str(row[0])
    ok = integrity_msg.lower() == "ok"
    fk_rows = conn.execute("PRAGMA foreign_key_check").fetchall()
    violations = tuple(str(r) for r in fk_rows) if fk_rows else ()
    if violations:
        ok = False
    return IntegrityResult(
        ok=ok,
        integrity_message=integrity_msg,
        foreign_key_violations=violations,
    )


def check_database(
    db_path: str | Path,
    *,
    foreign_keys: bool = True,
) -> IntegrityResult:
    """Open the database read-only and return integrity status."""
    path = Path(db_path)
    uri = f"file:{path.resolve()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        result = check_integrity(conn)
        if not foreign_keys:
            return IntegrityResult(
                ok=result.integrity_message.lower() == "ok",
                integrity_message=result.integrity_message,
                foreign_key_violations=(),
            )
        return result
    finally:
        conn.close()