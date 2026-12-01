#!/usr/bin/env python3
"""Verify Face Landmarker model presence (and optionally loadability)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--load", action="store_true", help="Attempt MediaPipe load")
    args = parser.parse_args()
    model = ROOT / "models" / "face_landmarker.task"
    if not model.is_file():
        print(f"MISSING {model}", file=sys.stderr)
        print("Run: python scripts/download_models.py", file=sys.stderr)
        return 1
    print(f"OK model size={model.stat().st_size} path={model}")
    if args.load:
        from src.utils.model_loader import verify_model_loadable

        verify_model_loadable(model)
        print("OK model loadable")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
