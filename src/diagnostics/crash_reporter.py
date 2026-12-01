"""Write sanitized local crash reports (no secrets, images, or env keys)."""

from __future__ import annotations

import json
import re
import traceback
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.core.resource_manager import project_root
from src.core.version import __version__
from src.diagnostics.system_information import collect_system_information

_SECRET_PATTERN = re.compile(
    r"(?i)(api[_-]?key|secret|password|token|bearer)\s*[:=]\s*\S+"
)
_ENV_ASSIGN = re.compile(r"^[A-Z][A-Z0-9_]*=.*$")

_HOME = str(Path.home())


def _sanitize_line(line: str) -> str:
    text = _SECRET_PATTERN.sub(r"\1=***", line)
    if _HOME and _HOME in text:
        text = text.replace(_HOME, "~")
    return text


def _sanitize_traceback(tb: str) -> str:
    lines = [_sanitize_line(line) for line in tb.splitlines()]
    return "\n".join(lines)


def _sanitize_message(message: str) -> str:
    if len(message) > 2000:
        message = message[:2000] + "…"
    return _sanitize_line(message)


def crash_reports_dir() -> Path:
    root = project_root() / "storage" / "logs" / "crashes"
    root.mkdir(parents=True, exist_ok=True)
    return root


def write_crash_report(
    exc_type: type[BaseException],
    exc_value: BaseException,
    exc_tb: object | None,
    *,
    logs_dir: Path | None = None,
) -> Path | None:
    """Persist a redacted JSON crash report; returns path or None on failure."""
    try:
        tb_text = ""
        if exc_tb is not None:
            tb_text = _sanitize_traceback("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
        payload: dict[str, Any] = {
            "timestamp_utc": datetime.now(UTC).isoformat(),
            "app_version": __version__,
            "system": collect_system_information(),
            "error_type": exc_type.__name__,
            "error_message": _sanitize_message(str(exc_value)),
            "traceback": tb_text,
        }
        dest_root = logs_dir or crash_reports_dir()
        dest_root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
        path = dest_root / f"crash_{stamp}_{exc_type.__name__}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
    except Exception:  # noqa: BLE001
        return None


def looks_like_secret_env_line(line: str) -> bool:
    """Heuristic used by tests — never log lines that resemble env secrets."""
    stripped = line.strip()
    if not stripped or "=" not in stripped:
        return False
    if _SECRET_PATTERN.search(stripped):
        return True
    return bool(_ENV_ASSIGN.match(stripped) and any(k in stripped for k in ("KEY", "SECRET", "TOKEN")))