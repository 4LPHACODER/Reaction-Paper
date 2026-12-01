"""Lightweight confetti overlay for celebrations."""

from __future__ import annotations

import random
from dataclasses import dataclass

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget


@dataclass
class _Particle:
    x: float
    y: float
    vx: float
    vy: float
    color: QColor
    size: float
    life: float


class ConfettiOverlay(QWidget):
    """Transparent overlay; ``cleanup()`` stops timers and clears particles."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        max_particles: int = 80,
        reduced_motion: bool = False,
        duration_ms: int = 3000,
    ) -> None:
        super().__init__(parent)
        self._max_particles = max(0, max_particles)
        self._reduced_motion = reduced_motion
        self._duration_ms = max(0, duration_ms)
        self._particles: list[_Particle] = []
        self._timer: QTimer | None = None
        self._stop_timer: QTimer | None = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    @property
    def particle_count(self) -> int:
        return len(self._particles)

    def start(self) -> None:
        if self._reduced_motion:
            self._flash_once()
            return
        self.cleanup()
        self._seed_particles()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        if self._duration_ms > 0:
            self._stop_timer = QTimer(self)
            self._stop_timer.setSingleShot(True)
            self._stop_timer.timeout.connect(self.stop)
            self._stop_timer.start(self._duration_ms)
        self.show()
        self.raise_()

    def stop(self) -> None:
        if self._timer is not None:
            self._timer.stop()
        if self._stop_timer is not None:
            self._stop_timer.stop()
        self._particles.clear()
        self.update()
        self.hide()

    def cleanup(self) -> None:
        self.stop()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        if not self._particles:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for p in self._particles:
            painter.setBrush(p.color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(p.x, p.y), p.size, p.size * 0.6)
        painter.end()

    def _flash_once(self) -> None:
        self._particles = [
            _Particle(
                self.width() * 0.5,
                self.height() * 0.3,
                0.0,
                0.0,
                QColor("#FFD54F"),
                6.0,
                1.0,
            )
        ]
        self.show()
        self.update()
        self.stop()

    def _seed_particles(self) -> None:
        w = max(1, self.width())
        h = max(1, self.height())
        palette = (
            QColor("#FF6B6B"),
            QColor("#4ECDC4"),
            QColor("#FFE66D"),
            QColor("#95E1D3"),
            QColor("#F38181"),
        )
        count = min(self._max_particles, 80)
        self._particles = []
        for _ in range(count):
            self._particles.append(
                _Particle(
                    random.uniform(0, w),
                    random.uniform(-20, h * 0.2),
                    random.uniform(-2.5, 2.5),
                    random.uniform(1.5, 5.0),
                    random.choice(palette),
                    random.uniform(3.0, 7.0),
                    random.uniform(2.0, 4.0),
                )
            )

    def _tick(self) -> None:
        if not self._particles:
            return
        h = max(1, self.height())
        gravity = 0.15
        alive: list[_Particle] = []
        for p in self._particles:
            p.x += p.vx
            p.y += p.vy
            p.vy += gravity
            p.life -= 0.016
            if p.y < h + 20 and p.life > 0:
                alive.append(p)
        self._particles = alive
        if not self._particles:
            self.stop()
            return
        self.update()