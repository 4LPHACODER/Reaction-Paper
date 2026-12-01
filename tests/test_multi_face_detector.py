"""Unit tests for multi-face detector output (synthetic / mocked MediaPipe)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np

from src.ai.detection_result import LandmarkPoint
from src.ai.face_detector import FaceDetector


@dataclass
class _FakeLm:
    x: float
    y: float
    z: float = 0.0


class _FakeCategory:
    def __init__(self, name: str, score: float) -> None:
        self.category_name = name
        self.score = score


def _fake_landmarker_result(face_specs: list[tuple[float, float, float, float]]) -> MagicMock:
    face_landmarks = []
    face_blendshapes = []
    for x_min, y_min, x_max, y_max in face_specs:
        face_landmarks.append(
            [
                _FakeLm(x_min, y_min),
                _FakeLm(x_max, y_max),
                _FakeLm((x_min + x_max) / 2, (y_min + y_max) / 2),
            ]
        )
        face_blendshapes.append([_FakeCategory("jawOpen", 0.4)])
    result = MagicMock()
    result.face_landmarks = face_landmarks
    result.face_blendshapes = face_blendshapes
    return result


def test_detect_emits_all_faces_and_primary_compat_fields() -> None:
    detector = FaceDetector(Path("/tmp/model.task"), max_faces=4)
    landmarker = MagicMock()
    landmarker.detect_for_video.return_value = _fake_landmarker_result(
        [
            (0.1, 0.2, 0.3, 0.4),
            (0.5, 0.2, 0.7, 0.4),
        ]
    )
    detector._landmarker = landmarker

    frame = np.zeros((64, 64, 3), dtype=np.uint8)
    output = detector.detect(frame, timestamp_ms=10)

    assert output.face_count == 2
    assert len(output.faces) == 2
    assert output.landmarks == output.faces[0].landmarks
    assert output.bounding_box == output.faces[0].bounding_box
    assert output.blendshapes.get("jawOpen") == 0.4
    assert output.faces[1].center_x > output.faces[0].center_x


def test_reconfigure_max_faces_reinitializes() -> None:
    detector = FaceDetector(Path("/tmp/model.task"), max_faces=1)
    with (
        patch.object(detector, "initialize") as init_mock,
        patch.object(detector, "close") as close_mock,
    ):
        detector.reconfigure_max_faces(4)
    close_mock.assert_called_once()
    assert detector.max_faces == 4
    init_mock.assert_called_once()


def test_face_observation_from_landmarks_metrics() -> None:
    detector = FaceDetector(Path("/tmp/model.task"), max_faces=1)
    landmarker = MagicMock()
    landmarker.detect_for_video.return_value = _fake_landmarker_result([(0.2, 0.2, 0.4, 0.5)])
    detector._landmarker = landmarker
    frame = np.zeros((32, 32, 3), dtype=np.uint8)
    output = detector.detect(frame, timestamp_ms=5)
    obs = output.faces[0]
    assert obs.face_width > 0
    assert obs.face_height > 0
    assert obs.face_area == obs.face_width * obs.face_height
    assert isinstance(obs.landmarks[0], LandmarkPoint)
