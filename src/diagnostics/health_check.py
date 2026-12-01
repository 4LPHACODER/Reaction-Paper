"""Programmatic startup health checks for CLI and in-app diagnostics."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Literal

from config.settings import Settings
from src.core.resource_manager import project_root, resource_path
from src.utils.model_loader import ensure_model_exists

HealthStatus = Literal["PASS", "FAIL", "WARN", "SKIP"]
HealthRow = tuple[str, HealthStatus, str]

_REQUIRED_NAMES = frozenset(
    {
        "python_version",
        "core_imports",
        "face_model",
        "storage_writable",
        "settings",
        "qt_bindings",
        "pdf_deps",
        "assets",
    }
)


def _row(name: str, status: HealthStatus, detail: str) -> HealthRow:
    return (name, status, detail)


def run_health_checks(
    settings: Settings | None = None,
    *,
    test_camera: bool = False,
    test_audio: bool = False,
) -> list[HealthRow]:
    """Return `(name, status, detail)` rows; camera/audio only when requested."""
    rows: list[HealthRow] = []

    py_ok = sys.version_info >= (3, 11)
    rows.append(
        _row(
            "python_version",
            "PASS" if py_ok else "FAIL",
            f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        )
    )

    try:
        importlib.import_module("src.game.game_engine")
        importlib.import_module("src.ai.face_detector")
        rows.append(_row("core_imports", "PASS", "Core modules import OK"))
    except Exception as exc:  # noqa: BLE001
        rows.append(_row("core_imports", "FAIL", str(exc)))

    model_path = None
    if settings is not None:
        model_path = settings.face_model_path
    else:
        try:
            model_path = Settings.load().face_landmarker_model_path
        except Exception as exc:  # noqa: BLE001
            rows.append(_row("face_model", "FAIL", f"Settings load failed: {exc}"))
            model_path = None
    if model_path is not None:
        try:
            ensure_model_exists(Path(model_path))
            rows.append(_row("face_model", "PASS", str(model_path)))
        except Exception as exc:  # noqa: BLE001
            rows.append(_row("face_model", "FAIL", str(exc)))

    storage_root = project_root() / "storage"
    try:
        storage_root.mkdir(parents=True, exist_ok=True)
        probe = storage_root / ".health_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        rows.append(_row("storage_writable", "PASS", str(storage_root)))
    except OSError as exc:
        rows.append(_row("storage_writable", "FAIL", str(exc)))

    if settings is None:
        try:
            settings = Settings.load()
            rows.append(_row("settings", "PASS", f"env={settings.app_env}"))
        except Exception as exc:  # noqa: BLE001
            rows.append(_row("settings", "FAIL", str(exc)))
            settings = None
    else:
        rows.append(_row("settings", "PASS", f"env={settings.app_env}"))

    try:
        from PySide6 import QtCore  # noqa: F401

        rows.append(_row("qt_bindings", "PASS", f"PySide6 {QtCore.__version__}"))
    except Exception as exc:  # noqa: BLE001
        rows.append(_row("qt_bindings", "FAIL", str(exc)))

    try:
        import reportlab  # noqa: F401

        try:
            import pypdf  # noqa: F401

            rows.append(_row("pdf_deps", "PASS", "reportlab + pypdf"))
        except Exception:
            rows.append(_row("pdf_deps", "PASS", "reportlab (pypdf optional)"))
    except Exception as exc:  # noqa: BLE001
        rows.append(_row("pdf_deps", "FAIL", str(exc)))

    asset_markers = (
        resource_path("assets"),
        resource_path("models"),
    )
    missing = [str(p) for p in asset_markers if not p.exists()]
    if missing:
        rows.append(_row("assets", "WARN", f"Missing: {', '.join(missing)}"))
    else:
        rows.append(_row("assets", "PASS", "assets/ and models/ present"))

    if test_camera:
        try:
            import cv2  # noqa: F401

            rows.append(_row("camera", "PASS", "OpenCV import OK (device not probed)"))
        except Exception as exc:  # noqa: BLE001
            rows.append(_row("camera", "FAIL", str(exc)))
    else:
        rows.append(_row("camera", "SKIP", "Not tested (use --camera)"))

    if test_audio:
        try:
            from PySide6.QtMultimedia import QMediaDevices  # noqa: F401

            rows.append(_row("audio", "PASS", "QtMultimedia import OK (device not probed)"))
        except Exception as exc:  # noqa: BLE001
            rows.append(_row("audio", "FAIL", str(exc)))
    else:
        rows.append(_row("audio", "SKIP", "Not tested (use --audio)"))

    return rows


def all_required_pass(rows: list[HealthRow]) -> bool:
    return all(not (name in _REQUIRED_NAMES and status == "FAIL") for name, status, _ in rows)