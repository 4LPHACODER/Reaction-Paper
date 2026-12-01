"""Local diagnostics: system info, health checks, performance, crash reports."""

from src.diagnostics.crash_reporter import write_crash_report
from src.diagnostics.health_check import run_health_checks
from src.diagnostics.performance_monitor import PerformanceMonitor, get_performance_monitor
from src.diagnostics.system_information import collect_system_information

__all__ = [
    "PerformanceMonitor",
    "collect_system_information",
    "get_performance_monitor",
    "run_health_checks",
    "write_crash_report",
]