#!/usr/bin/env python3
"""Verify Windows packaging environment basics."""

from __future__ import annotations

import platform
import sys
from pathlib import Path


def main() -> int:
    print(f"python={sys.version.split()[0]}")
    print(f"executable={sys.executable}")
    print(f"platform={platform.platform()}")
    print(f"machine={platform.machine()}")
    print(f"system={platform.system()}")
    bits = platform.architecture()[0]
    print(f"architecture={bits}")
    if platform.system() != "Windows":
        print("WARN: Not Windows — PyInstaller will not produce a native .exe here.")
        return 0
    if "64" not in bits and platform.machine().lower() not in {"amd64", "x86_64"}:
        print("ERROR: x86_64 Python required", file=sys.stderr)
        return 1
    root = Path(__file__).resolve().parents[2]
    print(f"project_root={root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
