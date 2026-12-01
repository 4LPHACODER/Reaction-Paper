"""SQLite connection helpers for match history."""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from src.database.migrations import apply_migrations

logger = logging.getLogger(__name__)

_integrity_checked: set[Path] = set()


def ensure_dir(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def connect(
    db_path: Path,
    *,
    run_integrity_check: bool = False,
) -> sqlite3.Connection:
    ensure_dir(db_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    apply_migrations(conn)
    resolved = db_path.resolve()
    if run_integrity_check and resolved not in _integrity_checked:
        from src.recovery.database_recovery import check_integrity

        result = check_integrity(conn)
        _integrity_checked.add(resolved)
        if not result.ok:
            logger.warning(
                "SQLite integrity check failed for %s: %s; fk_violations=%s",
                resolved,
                result.integrity_message,
                result.foreign_key_violations,
            )
    return conn
