#!/usr/bin/env python3
"""CLI wrapper for ``src.diagnostics.health_check``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import Settings  # noqa: E402
from src.diagnostics.health_check import all_required_pass, run_health_checks  # noqa: E402

_STATUS_WIDTH = 6
_NAME_WIDTH = 20


def _print_table(rows: list[tuple[str, str, str]]) -> None:
    print(f"{'CHECK':<{_NAME_WIDTH}}  {'STATUS':<{_STATUS_WIDTH}}  DETAIL")
    print("-" * 72)
    for name, status, detail in rows:
        print(f"{name:<{_NAME_WIDTH}}  {status:<{_STATUS_WIDTH}}  {detail}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Reaction Paper environment health check")
    parser.add_argument(
        "--camera",
        action="store_true",
        help="Include optional camera dependency check (device not opened)",
    )
    parser.add_argument(
        "--audio",
        action="store_true",
        help="Include optional audio dependency check (device not opened)",
    )
    args = parser.parse_args()
    try:
        settings = Settings.load()
    except Exception as exc:  # noqa: BLE001
        print(f"settings: FAIL  ({exc})", file=sys.stderr)
        return 1
    rows = run_health_checks(settings, test_camera=args.camera, test_audio=args.audio)
    _print_table(rows)
    return 0 if all_required_pass(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())