"""Runtime hook: lightweight frozen-path diagnostics (no biometrics / secrets)."""

from __future__ import annotations

import os
import sys


def _log(msg: str) -> None:
    if os.environ.get("RP_DEBUG_STARTUP", "").strip() in {"1", "true", "True"}:
        print(f"[runtime_hook] {msg}", file=sys.stderr)


if getattr(sys, "frozen", False):
    meipass = getattr(sys, "_MEIPASS", None)
    _log(f"frozen=True meipass={meipass}")
    # Prefer per-user storage in packaged production builds.
    os.environ.setdefault("APP_ENV", "production")
    os.environ.setdefault("STORAGE_MODE", "user_data")
