"""Filesystem guards for managed storage deletes."""

from __future__ import annotations

import shutil
from pathlib import Path


def assert_under_root(path: Path | str, root: Path | str) -> Path:
    """Resolve ``path`` and ensure it stays inside ``root`` (also resolved)."""
    resolved = Path(path).expanduser().resolve()
    root_resolved = Path(root).expanduser().resolve()
    if resolved == root_resolved:
        return resolved
    try:
        resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise ValueError(f"Path escapes managed root {root_resolved!s}: {path!r}") from exc
    return resolved


def safe_delete_under(path: Path | str, root: Path | str) -> None:
    """Delete a file or directory tree only when ``path`` is under ``root``."""
    target = assert_under_root(path, root)
    if target.is_dir():
        shutil.rmtree(target)
    elif target.exists() or target.is_symlink():
        target.unlink(missing_ok=True)