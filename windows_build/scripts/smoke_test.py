#!/usr/bin/env python3
"""Smoke-test a packaged ReactionPaper.exe via --self-test (no webcam)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("exe", type=Path)
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    exe = args.exe
    if not exe.is_file():
        print(f"MISSING {exe}", file=sys.stderr)
        return 1

    # Run from a different CWD to catch path bugs.
    cwd = exe.parent.parent if exe.parent.name.lower() != "system32" else exe.parent
    cmd = [str(exe), "--self-test"]
    print(f"Running: {cmd} cwd={cwd}")
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            check=False,
            capture_output=True,
            text=True,
            timeout=args.timeout,
        )
    except subprocess.TimeoutExpired:
        print("ERROR: self-test timed out", file=sys.stderr)
        return 1

    sys.stdout.write(proc.stdout or "")
    sys.stderr.write(proc.stderr or "")
    if proc.returncode != 0:
        print(f"ERROR: self-test exit={proc.returncode}", file=sys.stderr)
        return proc.returncode
    print("OK smoke self-test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
