#!/usr/bin/env python3
"""Write SHA256SUMS.txt for release artifacts."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Defaults to DIRECTORY/SHA256SUMS.txt",
    )
    args = parser.parse_args()
    directory = args.directory
    out = args.output or (directory / "SHA256SUMS.txt")
    lines: list[str] = []
    for path in sorted(directory.iterdir()):
        if not path.is_file():
            continue
        if path.name == "SHA256SUMS.txt":
            continue
        lines.append(f"{sha256(path)}  {path.name}")
    out.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    print(f"Wrote {out} ({len(lines)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
