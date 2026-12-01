"""Copy generated reports to user-selected destinations."""

from __future__ import annotations

import shutil
from pathlib import Path


def export_report(source: Path, destination: Path, *, overwrite: bool = False) -> Path:
    if not source.is_file():
        raise FileNotFoundError(source)
    dest = destination
    if dest.suffix.lower() != ".pdf":
        dest = dest.with_suffix(".pdf")
    if dest.exists() and not overwrite:
        raise FileExistsError(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)
    return dest
