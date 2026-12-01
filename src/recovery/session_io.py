"""Atomic session JSON writes and status constants."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

SESSION_STATUS_COMPLETED = "completed"
SESSION_STATUS_IN_PROGRESS = "in_progress"
SESSION_STATUS_INCOMPLETE = "incomplete"
SESSION_STATUS_ABANDONED = "abandoned"


def write_session_json(path: Path, payload: dict[str, Any], *, atomic: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2)
    if not atomic:
        path.write_text(text, encoding="utf-8")
        return
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, path)