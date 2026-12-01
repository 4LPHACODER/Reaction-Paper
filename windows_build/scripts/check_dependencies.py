#!/usr/bin/env python3
"""Import-check critical runtime packages and run pip check."""

from __future__ import annotations

import importlib
import subprocess
import sys

REQUIRED = (
    "PySide6",
    "mediapipe",
    "cv2",
    "numpy",
    "PIL",
    "reportlab",
    "dotenv",
)


def main() -> int:
    failed = False
    for name in REQUIRED:
        try:
            mod = importlib.import_module(name)
            ver = getattr(mod, "__version__", "?")
            print(f"OK  {name} ({ver})")
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {name}: {exc}", file=sys.stderr)
            failed = True
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        check=False,
        capture_output=True,
        text=True,
    )
    print(proc.stdout or proc.stderr or "pip check done")
    if proc.returncode != 0:
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
