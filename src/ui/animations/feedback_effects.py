"""Camera preview border pulse — visual feedback only."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget


class CameraBorderFlash:
    """Pulse border color on a QWidget via dynamic property (theme-aware QSS)."""

    def __init__(
        self,
        target: QWidget | None,
        *,
        reduced_motion: bool = False,
        enable_effects: bool = True,
        duration_ms: int = 400,
    ) -> None:
        self._target = target
        self._reduced_motion = reduced_motion
        self._enable_effects = enable_effects
        self._duration_ms = max(0, duration_ms)
        self._reset_timer: QTimer | None = None

    def pulse(self, kind: str = "correct") -> None:
        if self._target is None or not self._enable_effects:
            return
        state = kind if kind in {"correct", "incorrect", "capture"} else "correct"
        self._set_flash_state(state)

        # Do not animate styleSheet with QPropertyAnimation (PySide6 abort risk).
        delay = 80 if self._reduced_motion or self._duration_ms <= 0 else self._duration_ms
        if self._reset_timer is not None:
            self._reset_timer.stop()
            self._reset_timer.deleteLater()
        self._reset_timer = QTimer(self._target)
        self._reset_timer.setSingleShot(True)
        self._reset_timer.timeout.connect(self._restore)
        self._reset_timer.start(max(1, delay))

    def _set_flash_state(self, state: str) -> None:
        if self._target is None:
            return
        self._target.setProperty("flashState", state)
        style = self._target.style()
        if style is not None:
            style.unpolish(self._target)
            style.polish(self._target)
        self._target.update()

    def _restore(self) -> None:
        self._set_flash_state("")

    def flash_correct(self) -> None:
        self.pulse("correct")

    def flash_incorrect(self) -> None:
        self.pulse("incorrect")

    def flash_capture(self) -> None:
        self.pulse("capture")
