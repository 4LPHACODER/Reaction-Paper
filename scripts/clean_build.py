#!/usr/bin/env python3
"""Remove PyInstaller build artifacts safely (does not touch user storage)."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Only delete known packaging output paths inside the repo.
SAFE_TOP_LEVEL = ("build", "dist")
CACHE_GLOBS = ("**/pyinstaller", "**/PyInstaller")


def _rm_tree(path: Path, *, dry_run: bool) -> None:
    if not path.exists():
        return
    if dry_run:
        print(f"would remove: {path}")
        return
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean PyInstaller build outputs")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without deleting")
    args = parser.parse_args()

    for name in SAFE_TOP_LEVEL:
        _rm_tree(PROJECT_ROOT / name, dry_run=args.dry_run)

    for pattern in CACHE_GLOBS:
        for hit in PROJECT_ROOT.glob(pattern):
            if hit.is_dir() and PROJECT_ROOT in hit.resolve().parents:
                _rm_tree(hit, dry_run=args.dry_run)

    # PyInstaller specinfo next to spec (if any)
    specinfo = PROJECT_ROOT / "packaging" / "reaction_paper.specinfo"
    _rm_tree(specinfo, dry_run=args.dry_run)

    if args.dry_run:
        print("Dry run complete.")
    else:
        print("Removed build/, dist/, and PyInstaller caches (project-local only).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())