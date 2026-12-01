"""In-process performance counters (disabled unless explicitly enabled)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from threading import Lock


@dataclass
class PerformanceMonitor:
    """Local FPS and latency samples — no frame payloads or landmarks."""

    enabled: bool = False
    _lock: Lock = field(default_factory=Lock, repr=False)
    _fps_samples: deque[float] = field(default_factory=lambda: deque(maxlen=120), repr=False)
    _latency_ms: deque[float] = field(default_factory=lambda: deque(maxlen=120), repr=False)
    _counters: dict[str, int] = field(default_factory=dict, repr=False)

    def set_enabled(self, enabled: bool) -> None:
        with self._lock:
            self.enabled = bool(enabled)
            if not self.enabled:
                self._fps_samples.clear()
                self._latency_ms.clear()
                self._counters.clear()

    def record_fps(self, fps: float) -> None:
        if not self.enabled:
            return
        with self._lock:
            if fps > 0:
                self._fps_samples.append(float(fps))

    def record_latency_ms(self, milliseconds: float) -> None:
        if not self.enabled:
            return
        with self._lock:
            if milliseconds >= 0:
                self._latency_ms.append(float(milliseconds))

    def increment(self, name: str, amount: int = 1) -> None:
        if not self.enabled:
            return
        with self._lock:
            self._counters[name] = self._counters.get(name, 0) + int(amount)

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            if not self.enabled:
                return {"enabled": False}
            fps = list(self._fps_samples)
            lat = list(self._latency_ms)
            return {
                "enabled": True,
                "fps_sample_count": len(fps),
                "fps_last": fps[-1] if fps else None,
                "fps_avg": round(sum(fps) / len(fps), 2) if fps else None,
                "latency_ms_sample_count": len(lat),
                "latency_ms_last": lat[-1] if lat else None,
                "latency_ms_avg": round(sum(lat) / len(lat), 2) if lat else None,
                "counters": dict(self._counters),
            }


_global_monitor = PerformanceMonitor(enabled=False)


def get_performance_monitor() -> PerformanceMonitor:
    return _global_monitor


def configure_performance_monitor(enabled: bool) -> PerformanceMonitor:
    _global_monitor.set_enabled(enabled)
    return _global_monitor