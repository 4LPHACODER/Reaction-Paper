"""Qt property animations with reduced-motion and settings-aware shortcuts."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING, Literal

from PySide6.QtCore import QEasingCurve, QObject, QPropertyAnimation, QTimer
from PySide6.QtWidgets import QGraphicsOpacityEffect, QLabel, QWidget

if TYPE_CHECKING:
    from config.settings import Settings

SlideEdge = Literal["left", "right", "top", "bottom"]


class AnimationManager(QObject):
    """Visual-only animations; does not touch game engine state."""

    def __init__(
        self,
        *,
        enable_animations: bool = True,
        reduced_motion: bool = False,
        default_duration_ms: int = 250,
        countdown_duration_ms: int = 800,
        score_duration_ms: int = 500,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.enable_animations = enable_animations
        self.reduced_motion = reduced_motion
        self.default_duration_ms = max(0, default_duration_ms)
        self.countdown_duration_ms = max(0, countdown_duration_ms)
        self.score_duration_ms = max(0, score_duration_ms)
        self._active: list[QPropertyAnimation] = []
        self._countup_timer: QTimer | None = None
        self._countup_target: int | None = None
        self._countdown_reset_timer: QTimer | None = None

    @classmethod
    def from_settings(
        cls,
        settings: Settings,
        *,
        parent: QObject | None = None,
    ) -> AnimationManager:
        return cls(
            enable_animations=bool(getattr(settings, "enable_animations", True)),
            reduced_motion=bool(getattr(settings, "enable_reduced_motion", False)),
            default_duration_ms=int(getattr(settings, "animation_duration_ms", 250)),
            countdown_duration_ms=int(getattr(settings, "countdown_animation_ms", 800)),
            score_duration_ms=int(getattr(settings, "score_animation_ms", 500)),
            parent=parent,
        )

    def dispose(self) -> None:
        """Stop timers/animations and schedule Qt deletion while the app is alive."""
        for anim in list(self._active):
            with contextlib.suppress(RuntimeError):
                anim.stop()
        self._active.clear()
        for timer_attr in ("_countup_timer", "_countdown_reset_timer"):
            timer = getattr(self, timer_attr, None)
            if timer is not None:
                with contextlib.suppress(RuntimeError):
                    timer.stop()
                    timer.deleteLater()
                setattr(self, timer_attr, None)
        self._countup_target = None
        self.deleteLater()

    def fade_in(
        self,
        widget: QWidget | None,
        *,
        duration_ms: int | None = None,
        end_opacity: float = 1.0,
    ) -> QPropertyAnimation | None:
        if widget is None:
            return None
        duration = self._duration(duration_ms)
        if self._instant(duration):
            self._set_opacity(widget, end_opacity)
            return None
        effect = self._ensure_opacity_effect(widget)
        effect.setOpacity(0.0)
        anim = QPropertyAnimation(effect, b"opacity", widget)
        anim.setDuration(duration)
        anim.setStartValue(0.0)
        anim.setEndValue(end_opacity)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._track(anim)
        anim.start()
        return anim

    def fade_out(
        self,
        widget: QWidget | None,
        *,
        duration_ms: int | None = None,
    ) -> QPropertyAnimation | None:
        if widget is None:
            return None
        duration = self._duration(duration_ms)
        if self._instant(duration):
            self._set_opacity(widget, 0.0)
            return None
        effect = self._ensure_opacity_effect(widget)
        start = effect.opacity()
        anim = QPropertyAnimation(effect, b"opacity", widget)
        anim.setDuration(duration)
        anim.setStartValue(start)
        anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.InCubic)
        self._track(anim)
        anim.start()
        return anim

    def slide(
        self,
        widget: QWidget | None,
        *,
        edge: SlideEdge = "bottom",
        offset_px: int = 40,
        duration_ms: int | None = None,
    ) -> QPropertyAnimation | None:
        if widget is None:
            return None
        duration = self._duration(duration_ms)
        end = widget.pos()
        start = self._slide_start_pos(widget, edge, offset_px, end)
        if self._instant(duration):
            widget.move(end)
            return None
        widget.move(start)
        anim = QPropertyAnimation(widget, b"pos", widget)
        anim.setDuration(duration)
        anim.setStartValue(start)
        anim.setEndValue(end)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._track(anim)
        anim.start()
        return anim

    def animate_countdown_display(self, label: QLabel | None, value: int | str) -> None:
        """Update countdown label text. Avoid styleSheet property animations (PySide6 abort risk)."""
        if label is None or not _widget_alive(label):
            return
        label.setText(str(value))

    def animate_score_countup(
        self,
        label: QLabel | None,
        from_v: int,
        to_v: int,
        duration_ms: int | None = None,
    ) -> QPropertyAnimation | None:
        """Visual count-up on ``label`` only; never mutates engine scores."""
        if label is None or not _widget_alive(label):
            return None
        duration = self._duration(duration_ms if duration_ms is not None else self.score_duration_ms)
        if self._instant(duration) or from_v == to_v:
            label.setText(str(to_v))
            self._countup_target = None
            return None

        # Already counting toward this value — don't restart timers every UI tick.
        if (
            self._countup_timer is not None
            and self._countup_timer.isActive()
            and self._countup_target == to_v
        ):
            return None

        self._stop_countup_timer()
        self._countup_target = to_v

        steps = max(1, min(abs(to_v - from_v), 40))
        step_ms = max(16, duration // steps)
        counter = {"i": 0}

        def _tick() -> None:
            if not _widget_alive(label):
                self._stop_countup_timer()
                return
            counter["i"] += 1
            t = min(1.0, counter["i"] / steps)
            eased = t * (2.0 - t)
            current = int(round(from_v + (to_v - from_v) * eased))
            label.setText(str(current))
            if counter["i"] >= steps:
                label.setText(str(to_v))
                self._stop_countup_timer()
                self._countup_target = None

        self._countup_timer = QTimer(self)
        self._countup_timer.setInterval(step_ms)
        self._countup_timer.timeout.connect(_tick)
        self._countup_timer.start()
        return None

    def _stop_countup_timer(self) -> None:
        if self._countup_timer is None:
            return
        self._countup_timer.stop()
        with contextlib.suppress(RuntimeError):
            self._countup_timer.timeout.disconnect()
        self._countup_timer.deleteLater()
        self._countup_timer = None

    def _motion_allowed(self) -> bool:
        return self.enable_animations and not self.reduced_motion

    def _instant(self, duration_ms: int) -> bool:
        if not self.enable_animations:
            return True
        if self.reduced_motion:
            return True
        return duration_ms <= 0

    def _duration(self, duration_ms: int | None) -> int:
        if duration_ms is None:
            return self.default_duration_ms
        return max(0, int(duration_ms))

    def _track(self, anim: QPropertyAnimation) -> None:
        self._active.append(anim)
        anim.finished.connect(lambda: self._discard(anim))

    def _discard(self, anim: QPropertyAnimation) -> None:
        with contextlib.suppress(ValueError):
            self._active.remove(anim)

    @staticmethod
    def _ensure_opacity_effect(widget: QWidget) -> QGraphicsOpacityEffect:
        effect = widget.graphicsEffect()
        if isinstance(effect, QGraphicsOpacityEffect):
            return effect
        opacity = QGraphicsOpacityEffect(widget)
        opacity.setOpacity(1.0)
        widget.setGraphicsEffect(opacity)
        return opacity

    @staticmethod
    def _set_opacity(widget: QWidget, value: float) -> None:
        effect = widget.graphicsEffect()
        if isinstance(effect, QGraphicsOpacityEffect):
            effect.setOpacity(value)
        else:
            widget.setWindowOpacity(value)

    @staticmethod
    def _slide_start_pos(
        widget: QWidget, edge: SlideEdge, offset: int, end
    ):
        from PySide6.QtCore import QPoint

        if edge == "left":
            return QPoint(end.x() - offset, end.y())
        if edge == "right":
            return QPoint(end.x() + offset, end.y())
        if edge == "top":
            return QPoint(end.x(), end.y() - offset)
        return QPoint(end.x(), end.y() + offset)


def _widget_alive(widget: QWidget | None) -> bool:
    if widget is None:
        return False
    try:
        from shiboken6 import isValid

        return bool(isValid(widget))
    except Exception:  # noqa: BLE001
        with contextlib.suppress(RuntimeError):
            widget.objectName()
            return True
        return False