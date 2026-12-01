#!/usr/bin/env python3
"""Verify PyInstaller onedir output under dist/ReactionPaper/."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = PROJECT_ROOT / "dist" / "ReactionPaper"


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    exe_name = "ReactionPaper.exe" if sys.platform == "win32" else "ReactionPaper"
    exe = DIST_DIR / exe_name
    if not exe.is_file():
        errors.append(f"Missing executable: {exe}")
    elif not (sys.platform == "win32" or exe.stat().st_mode & 0o111):
        warnings.append(f"Executable may not be marked executable: {exe}")

    internal = DIST_DIR / "_internal"
    if not internal.is_dir():
        errors.append(f"Missing PyInstaller _internal directory: {internal}")

    expected_asset_markers = [
        DIST_DIR / "_internal" / "assets" / "branding",
        DIST_DIR / "_internal" / "assets" / "sounds",
        DIST_DIR / "_internal" / "assets" / "expressions",
    ]
    # PyInstaller may place datas next to exe on some versions — check both layouts.
    for marker in expected_asset_markers:
        alt = DIST_DIR / "assets" / marker.parts[-2] / marker.parts[-1]
        if marker.is_dir() or alt.is_dir():
            continue
        errors.append(f"Missing bundled assets path (checked {marker} and {alt})")

    model_paths = [
        DIST_DIR / "_internal" / "models" / "face_landmarker.task",
        DIST_DIR / "models" / "face_landmarker.task",
    ]
    if not any(p.is_file() for p in model_paths):
        warnings.append(
            "face_landmarker.task not found in bundle — run scripts/download_models.py before building"
        )

    for msg in warnings:
        print(f"WARNING: {msg}", file=sys.stderr)
    for msg in errors:
        print(f"ERROR: {msg}", file=sys.stderr)

    if errors:
        return 1
    print(f"OK: verified onedir build at {DIST_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())