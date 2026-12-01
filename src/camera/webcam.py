"""OpenCV webcam capture service."""

from __future__ import annotations

import time
from typing import Any

import cv2
import numpy as np

from src.core.enums import CameraState
from src.core.exceptions import CameraDisconnectedError, CameraError
from src.utils.logger import get_logger

logger = get_logger("webcam")


class Webcam:
    """Manage a single OpenCV VideoCapture instance."""

    def __init__(
        self,
        index: int = 0,
        *,
        width: int = 1280,
        height: int = 720,
        fps: int = 30,
        mirror: bool = True,
        backend: str = "auto",
    ) -> None:
        self.index = index
        self.width = width
        self.height = height
        self.fps = fps
        self.mirror = mirror
        self.backend = backend.lower()
        self._capture: cv2.VideoCapture | None = None
        self.state = CameraState.STOPPED
        self._frame_count = 0
        self._fps_started_at = 0.0
        self.actual_fps = 0.0

    @property
    def is_open(self) -> bool:
        return self._capture is not None and self._capture.isOpened()

    def _resolve_backend(self) -> int:
        mapping = {
            "auto": 0,
            "any": getattr(cv2, "CAP_ANY", 0),
            "v4l2": getattr(cv2, "CAP_V4L2", 0),
            "gstreamer": getattr(cv2, "CAP_GSTREAMER", 0),
            # Windows-oriented OpenCV backends
            "msmf": getattr(cv2, "CAP_MSMF", 0),
            "dshow": getattr(cv2, "CAP_DSHOW", 0),
            "directshow": getattr(cv2, "CAP_DSHOW", 0),
        }
        return mapping.get(self.backend, 0)

    def open(self) -> None:
        if self.is_open:
            return
        self.state = CameraState.STARTING
        backend = self._resolve_backend()
        try:
            if backend:
                capture = cv2.VideoCapture(self.index, backend)
            else:
                capture = cv2.VideoCapture(self.index)
        except Exception as exc:  # noqa: BLE001
            self.state = CameraState.ERROR
            raise CameraError(f"Failed to open camera index {self.index}: {exc}") from exc

        if not capture.isOpened():
            capture.release()
            self.state = CameraState.ERROR
            raise CameraError(
                f"Camera index {self.index} is unavailable. "
                "Check that a webcam is connected and not used by another application."
            )

        capture.set(cv2.CAP_PROP_FRAME_WIDTH, float(self.width))
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, float(self.height))
        capture.set(cv2.CAP_PROP_FPS, float(self.fps))

        self._capture = capture
        self.state = CameraState.RUNNING
        self._frame_count = 0
        self._fps_started_at = time.monotonic()
        self.actual_fps = 0.0
        logger.info(
            "Camera opened index=%s requested=%sx%s@%s",
            self.index,
            self.width,
            self.height,
            self.fps,
        )

    def read(self) -> tuple[bool, np.ndarray | None]:
        if not self.is_open or self._capture is None:
            raise CameraError("Camera is not open")

        ok, frame = self._capture.read()
        if not ok or frame is None:
            self.state = CameraState.DISCONNECTED
            raise CameraDisconnectedError("Camera read failed; device may be disconnected")

        if self.mirror:
            frame = cv2.flip(frame, 1)

        self._frame_count += 1
        elapsed = time.monotonic() - self._fps_started_at
        if elapsed >= 1.0:
            self.actual_fps = self._frame_count / elapsed
            self._frame_count = 0
            self._fps_started_at = time.monotonic()

        return True, frame

    def get_properties(self) -> dict[str, Any]:
        if not self.is_open or self._capture is None:
            return {
                "width": self.width,
                "height": self.height,
                "fps": self.fps,
                "actual_fps": self.actual_fps,
                "state": self.state.value,
            }
        return {
            "width": int(self._capture.get(cv2.CAP_PROP_FRAME_WIDTH) or self.width),
            "height": int(self._capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or self.height),
            "fps": float(self._capture.get(cv2.CAP_PROP_FPS) or self.fps),
            "actual_fps": self.actual_fps,
            "state": self.state.value,
        }

    def release(self) -> None:
        if self._capture is not None:
            try:
                self._capture.release()
            except Exception:  # noqa: BLE001
                logger.exception("Error releasing camera")
            self._capture = None
        self.state = CameraState.STOPPED
        logger.info("Camera released")
