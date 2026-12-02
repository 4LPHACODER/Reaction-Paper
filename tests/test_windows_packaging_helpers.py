"""Unit tests for Windows packaging helpers (runnable on Linux)."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest import mock

import pytest

from src.camera.webcam import Webcam
from src.core import resource_manager as rm


def test_windows_user_storage_uses_localappdata(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(rm.sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setattr(rm, "is_frozen", lambda: True)
    roots = rm.resolve_storage_roots()
    assert roots.data_root == (tmp_path / "Local" / "ReactionPaper").resolve()
    assert roots.captures.name == "captures"
    assert roots.music.name == "music"


def test_linux_user_storage_still_xdg(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(rm.sys, "platform", "linux")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setattr(rm, "is_frozen", lambda: True)
    roots = rm.resolve_storage_roots()
    assert roots.data_root == (tmp_path / "share" / "reaction-paper").resolve()


def test_webcam_backends_include_windows_aliases() -> None:
    cam = Webcam(backend="msmf")
    assert cam._resolve_backend() == getattr(__import__("cv2"), "CAP_MSMF", 0)  # noqa: SLF001
    cam2 = Webcam(backend="dshow")
    assert cam2._resolve_backend() == getattr(__import__("cv2"), "CAP_DSHOW", 0)  # noqa: SLF001
    cam3 = Webcam(backend="auto")
    assert cam3._resolve_backend() == 0  # noqa: SLF001


def test_self_test_entrypoint_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    # Import main after path is set by pytest root.
    import main as app_main

    code = app_main.main(["--self-test"])
    assert code in {0, 1}  # 1 only if required health checks fail in env


def test_prepare_assets_writes_ico() -> None:
    root = Path(__file__).resolve().parents[1]
    ico = root / "windows_build" / "resources" / "app_icon.ico"
    assert ico.is_file()
    assert ico.stat().st_size > 100
    assert ico.read_bytes()[:4] == b"\x00\x00\x01\x00"


def test_verify_executable_rejects_non_pe(tmp_path: Path) -> None:
    fake = tmp_path / "ReactionPaper.exe"
    fake.write_bytes(b"not-a-pe")
    script = Path(__file__).resolve().parents[1] / "windows_build" / "scripts" / "verify_executable.py"
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(script), str(fake)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0


def test_pyinstaller_excludes_do_not_break_runtime_imports() -> None:
    """Regression: matplotlib was excluded but mediapipe's vision package imports it."""
    root = Path(__file__).resolve().parents[1]
    scripts = str(root / "windows_build" / "scripts")
    sys.path.insert(0, scripts)
    try:
        import pyinstaller_common as pc
    finally:
        sys.path.remove(scripts)

    # Everything the app transitively imports at startup must not be excluded.
    required = {"matplotlib", "numpy", "cv2", "PIL", "PySide6", "mediapipe", "reportlab"}
    assert not required & set(pc.EXCLUDES)


def test_core_imports_health_check_passes() -> None:
    from src.diagnostics.health_check import run_health_checks

    rows = {name: (status, detail) for name, status, detail in run_health_checks()}
    assert rows["core_imports"][0] == "PASS", rows["core_imports"]
