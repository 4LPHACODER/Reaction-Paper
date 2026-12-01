"""Phase 7 diagnostics package tests."""

from __future__ import annotations

import json
from pathlib import Path

from src.diagnostics.crash_reporter import write_crash_report
from src.diagnostics.health_check import all_required_pass, run_health_checks
from src.diagnostics.performance_monitor import PerformanceMonitor


def test_health_check_returns_status_tuples() -> None:
    rows = run_health_checks(test_camera=False, test_audio=False)
    assert rows
    for name, status, detail in rows:
        assert isinstance(name, str) and name
        assert status in {"PASS", "FAIL", "WARN", "SKIP"}
        assert isinstance(detail, str)
    assert all_required_pass(rows) in {True, False}


def test_crash_reporter_redacts_home_and_secrets(tmp_path: Path) -> None:
    home = str(Path.home())
    try:
        raise RuntimeError(f"broken at {home} token=supersecret API_KEY=abc123")
    except RuntimeError as exc:
        path = write_crash_report(type(exc), exc, exc.__traceback__, logs_dir=tmp_path)
    assert path is not None
    data = json.loads(path.read_text(encoding="utf-8"))
    blob = json.dumps(data)
    assert home not in blob
    assert "abc123" not in blob
    assert "***" in data["error_message"] or "API_KEY" in data["error_message"]


def test_performance_monitor_noop_when_disabled() -> None:
    monitor = PerformanceMonitor(enabled=False)
    monitor.record_fps(30.0)
    monitor.record_latency_ms(12.0)
    monitor.increment("frames")
    snap = monitor.snapshot()
    assert snap.get("enabled") is False
    assert "fps_avg" not in snap