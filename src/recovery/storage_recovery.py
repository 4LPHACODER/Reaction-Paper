"""Ensure managed storage directories exist and optional temp cleanup."""

from __future__ import annotations

import logging
from pathlib import Path

from src.utils.path_sandbox import safe_delete_under

logger = logging.getLogger(__name__)

_DEFAULT_TEMP_GLOBS = ("*.tmp", "*.part", "*.partial")


def ensure_storage_dirs(
    *,
    session_dir: Path,
    multiplayer_session_dir: Path,
    pdf_temp_dir: Path,
    reports_dir: Path | None = None,
    logs_dir: Path | None = None,
) -> None:
    """Create standard storage folders used by session and report persistence."""
    for directory in (
        session_dir,
        multiplayer_session_dir,
        pdf_temp_dir,
        reports_dir,
        logs_dir,
    ):
        if directory is not None:
            directory.mkdir(parents=True, exist_ok=True)
    txn = multiplayer_session_dir / ".transactions"
    txn.mkdir(parents=True, exist_ok=True)


def cleanup_managed_temp(
    temp_root: Path,
    *,
    managed_root: Path,
    patterns: tuple[str, ...] = _DEFAULT_TEMP_GLOBS,
    max_age_seconds: float | None = None,
) -> int:
    """
    Remove stale temp files only under ``managed_root`` (via path sandbox).

    Returns the number of files removed.
    """
    import time

    if not temp_root.is_dir():
        return 0
    removed = 0
    now = time.time()
    for pattern in patterns:
        for candidate in temp_root.glob(pattern):
            if not candidate.is_file():
                continue
            if max_age_seconds is not None:
                age = now - candidate.stat().st_mtime
                if age < max_age_seconds:
                    continue
            try:
                safe_delete_under(candidate, managed_root)
                removed += 1
            except ValueError as exc:
                logger.warning("Skipped temp cleanup outside managed root: %s", exc)
    return removed