#!/usr/bin/env python3
"""Verify Reaction Paper Phase 1 runtime environment."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

REQUIRED_MODULES = [
    "cv2",
    "mediapipe",
    "numpy",
    "PySide6",
    "dotenv",
    "PIL",
    "pytest",
    "ruff",
]


def main() -> int:
    print(f"Python: {sys.version.split()[0]} ({sys.executable})")
    version = sys.version_info
    if (version.major, version.minor) != (3, 11):
        print("ERROR: Python 3.11.x is required for Phase 1.")
        return 1

    failures: list[str] = []
    for name in REQUIRED_MODULES:
        try:
            module = importlib.import_module(name)
            module_version = getattr(module, "__version__", "unknown")
            print(f"OK  {name:12} {module_version}")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {exc}")
            print(f"ERR {name:12} {exc}")

    try:
        from config.settings import Settings
        from src.utils.model_loader import ensure_model_exists

        settings = Settings.load()
        ensure_model_exists(settings.face_model_path)
        print(f"OK  model        {settings.face_model_path}")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"model/settings: {exc}")
        print(f"ERR model/settings {exc}")

    # Dual OpenCV package warning
    try:
        import subprocess

        opencv_python = subprocess.run(
            [sys.executable, "-m", "pip", "show", "opencv-python"],
            check=False,
            capture_output=True,
            text=True,
        )
        opencv_contrib = subprocess.run(
            [sys.executable, "-m", "pip", "show", "opencv-contrib-python"],
            check=False,
            capture_output=True,
            text=True,
        )
        if opencv_python.returncode == 0 and opencv_contrib.returncode == 0:
            print("WARN both opencv-python and opencv-contrib-python are installed")
    except Exception:  # noqa: BLE001
        pass

    if failures:
        print("\nEnvironment check failed:")
        for item in failures:
            print(f"  - {item}")
        return 1

    print("\nEnvironment check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
