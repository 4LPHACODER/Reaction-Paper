"""Schema migrations for match history."""

from __future__ import annotations

import sqlite3

SCHEMA_VERSION = 2

_CREATE_MATCHES = """
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL UNIQUE,
    mode TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    player_count INTEGER NOT NULL,
    winner_names TEXT NOT NULL,
    top_score INTEGER NOT NULL,
    status TEXT NOT NULL,
    session_path TEXT,
    report_refs_json TEXT NOT NULL DEFAULT '{}'
);
"""

_CREATE_VERSION = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER NOT NULL
);
"""


def _current_version(conn: sqlite3.Connection) -> int:
    try:
        row = conn.execute("SELECT version FROM schema_version LIMIT 1").fetchone()
    except sqlite3.OperationalError:
        return 0
    if row is None:
        return 0
    return int(row[0])


_INDEX_COMPLETED_AT = """
CREATE INDEX IF NOT EXISTS idx_matches_completed_at ON matches(completed_at DESC);
"""


def apply_migrations(conn: sqlite3.Connection) -> None:
    version = _current_version(conn)
    if version < 1:
        conn.execute(_CREATE_MATCHES)
        conn.execute(_CREATE_VERSION)
        conn.execute("INSERT INTO schema_version (version) VALUES (?)", (1,))
        version = 1
    if version < 2:
        conn.execute(_INDEX_COMPLETED_AT)
        conn.execute("UPDATE schema_version SET version = ?", (2,))
    conn.commit()
