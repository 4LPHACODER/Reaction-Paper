"""Best-effort system and runtime information without raising."""

from __future__ import annotations

import os
import platform
import sys
from typing import Any

from src.core.version import APP_NAME, __version__


def _optional_memory_mb() -> float | None:
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF)
        # ru_maxrss is kilobytes on Linux, bytes on macOS
        if sys.platform == "darwin":
            return round(usage.ru_maxrss / (1024 * 1024), 2)
        return round(usage.ru_maxrss / 1024, 2)
    except Exception:  # noqa: BLE001
        return None


def _optional_cpu_count() -> int | None:
    try:
        return os.cpu_count()
    except Exception:  # noqa: BLE001
        return None


def collect_system_information() -> dict[str, Any]:
    """Return a JSON-serializable snapshot of OS, Python, and app identity."""
    info: dict[str, Any] = {
        "app_name": APP_NAME,
        "app_version": __version__,
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform_system": platform.system(),
        "platform_release": platform.release(),
        "platform_machine": platform.machine(),
        "platform_version": platform.version(),
    }
    cpu = _optional_cpu_count()
    if cpu is not None:
        info["cpu_count"] = cpu
    mem = _optional_memory_mb()
    if mem is not None:
        info["memory_rss_mb_approx"] = mem
    return info