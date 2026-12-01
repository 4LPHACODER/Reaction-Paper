#!/usr/bin/env python3
"""Zip successful Windows dist outputs into windows_build/releases/."""

from __future__ import annotations

import argparse
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _zip_dir(src: Path, dest_zip: Path) -> None:
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(src.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(src.parent).as_posix())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("onedir", "onefile", "debug"), required=True)
    args = parser.parse_args()

    from src.core.version import __version__

    releases = ROOT / "windows_build" / "releases"
    releases.mkdir(parents=True, exist_ok=True)
    dist = ROOT / "windows_build" / "dist"

    if args.mode == "onedir":
        src = dist / "onedir" / "ReactionPaper"
        if not (src / "ReactionPaper.exe").is_file() and not any(src.glob("ReactionPaper*")):
            # PyInstaller may place COLLECT under dist/onedir depending on --distpath
            alt = dist / "onedir" / "ReactionPaper"
            src = alt
        # Also accept PyInstaller default collect name under distpath
        if not src.is_dir():
            candidates = list((dist / "onedir").glob("**/ReactionPaper.exe"))
            if not candidates:
                print("ERROR: onedir ReactionPaper.exe not found", file=sys.stderr)
                return 1
            src = candidates[0].parent
        out = releases / f"ReactionPaper-v{__version__}-windows-x64.zip"
        _zip_dir(src, out)
        print(f"OK {out}")
    elif args.mode == "onefile":
        exe = dist / "onefile" / "ReactionPaper.exe"
        if not exe.is_file():
            print(f"ERROR: missing {exe}", file=sys.stderr)
            return 1
        out = releases / f"ReactionPaper-v{__version__}-single-exe.zip"
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(exe, exe.name)
            readme = ROOT / "windows_build" / "README.md"
            if readme.is_file():
                zf.write(readme, "README.md")
        print(f"OK {out}")
    else:
        src_candidates = list((dist / "debug").glob("**/ReactionPaper_Debug.exe"))
        if not src_candidates:
            print("ERROR: debug exe not found", file=sys.stderr)
            return 1
        src = src_candidates[0].parent
        out = releases / f"ReactionPaper-v{__version__}-debug-windows-x64.zip"
        _zip_dir(src, out)
        print(f"OK {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
