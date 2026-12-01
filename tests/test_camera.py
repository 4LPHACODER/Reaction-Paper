"""Camera service and worker lifecycle tests with mocks."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from config.settings import PROJECT_ROOT, Settings
from src.ai.detection_result import DetectionResult
from src.camera.frame_processor import FrameProcessor, bgr_to_rgb
from src.camera.webcam import Webcam
from src.core.enums import CameraState, ExpressionLabel, TrackingStatus, ValidationStatus
from src.core.exceptions import CameraDisconnectedError, CameraError


@pytest.fixture
def qt_app(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QCoreApplication

    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication(sys.argv)
    return app


def test_bgr_to_rgb_conversion() -> None:
    frame = np.zeros((10, 10, 3), dtype=np.uint8)
    frame[:, :] = (255, 0, 0)  # BGR blue
    rgb = bgr_to_rgb(frame)
    assert rgb.shape == frame.shape
    assert tuple(rgb[0, 0]) == (0, 0, 255)


def test_camera_initialization_failure() -> None:
    webcam = Webcam(index=0)
    fake_capture = MagicMock()
    fake_capture.isOpened.return_value = False
    with (
        patch("src.camera.webcam.cv2.VideoCapture", return_value=fake_capture),
        pytest.raises(CameraError, match="unavailable"),
    ):
        webcam.open()
    assert webcam.state == CameraState.ERROR
    fake_capture.release.assert_called_once()


def test_camera_read_failure_raises_disconnected() -> None:
    webcam = Webcam(index=0, mirror=False)
    fake_capture = MagicMock()
    fake_capture.isOpened.return_value = True
    fake_capture.read.return_value = (False, None)
    fake_capture.get.return_value = 0
    with patch("src.camera.webcam.cv2.VideoCapture", return_value=fake_capture):
        webcam.open()
        with pytest.raises(CameraDisconnectedError):
            webcam.read()
    assert webcam.state == CameraState.DISCONNECTED


def test_camera_resource_release() -> None:
    webcam = Webcam(index=0)
    fake_capture = MagicMock()
    fake_capture.isOpened.return_value = True
    fake_capture.get.return_value = 640
    with patch("src.camera.webcam.cv2.VideoCapture", return_value=fake_capture):
        webcam.open()
        webcam.release()
    fake_capture.release.assert_called()
    assert webcam.state == CameraState.STOPPED
    assert webcam.is_open is False


def test_frame_processor_annotate_empty_result() -> None:
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    result = DetectionResult.empty(
        timestamp=0.0,
        target_expression=ExpressionLabel.SMILE,
        tracking_status=TrackingStatus.SEARCHING,
        validation_status=ValidationStatus.NO_FACE,
    )
    annotated = FrameProcessor.annotate(
        frame,
        result,
        draw_landmarks=True,
        draw_bounding_box=True,
        show_score=True,
        show_fps=True,
        mirrored=True,
    )
    assert annotated.shape == frame.shape


def test_camera_worker_shutdown(qt_app) -> None:
    from src.ui.camera_worker import CameraWorker

    settings = Settings.load(project_root=PROJECT_ROOT, environ={"CAMERA_INDEX": "0"})
    assert isinstance(settings.face_model_path, Path)

    worker = CameraWorker(settings)
    fake_webcam = MagicMock()
    fake_webcam.actual_fps = 0.0
    fake_webcam.get_properties.return_value = {"width": 640, "height": 480}
    fake_webcam.read.side_effect = CameraError("forced stop")

    fake_detector = MagicMock()
    fake_detector.initialize.return_value = None

    with (
        patch("src.ui.camera_worker.Webcam", return_value=fake_webcam),
        patch("src.ui.camera_worker.FaceDetector", return_value=fake_detector),
    ):
        worker.start()
        assert worker.wait(5000)
        fake_webcam.release.assert_called()
        fake_detector.close.assert_called()
    assert not worker.isRunning()
