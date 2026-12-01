"""MediaPipe Tasks Vision Face Landmarker wrapper."""

from __future__ import annotations

from pathlib import Path

import mediapipe as mp
import numpy as np
from mediapipe.tasks.python.core import base_options as base_options_module
from mediapipe.tasks.python.vision import face_landmarker as face_landmarker_module
from mediapipe.tasks.python.vision.core import vision_task_running_mode

from src.ai.detection_result import BoundingBox, LandmarkPoint
from src.ai.expression_features import blendshapes_to_dict
from src.ai.face_observation import FaceObservation
from src.core.exceptions import FaceDetectionError, ModelNotFoundError
from src.utils.logger import get_logger
from src.utils.model_loader import ensure_model_exists

BaseOptions = base_options_module.BaseOptions
FaceLandmarker = face_landmarker_module.FaceLandmarker
FaceLandmarkerOptions = face_landmarker_module.FaceLandmarkerOptions
RunningMode = vision_task_running_mode.VisionTaskRunningMode

logger = get_logger("face_detector")


class FaceDetectionOutput:
    """Raw MediaPipe detection output used by the camera pipeline."""

    __slots__ = ("face_count", "landmarks", "bounding_box", "blendshapes", "faces")

    def __init__(
        self,
        *,
        face_count: int,
        landmarks: tuple[LandmarkPoint, ...] = (),
        bounding_box: BoundingBox | None = None,
        blendshapes: dict[str, float] | None = None,
        faces: tuple[FaceObservation, ...] = (),
    ) -> None:
        self.face_count = face_count
        self.landmarks = landmarks
        self.bounding_box = bounding_box
        self.blendshapes = blendshapes or {}
        self.faces = faces


class FaceDetector:
    """Detect facial landmarks and blendshapes in VIDEO running mode."""

    def __init__(
        self,
        model_path: Path,
        *,
        max_faces: int = 1,
        min_face_detection_confidence: float = 0.70,
        min_face_presence_confidence: float = 0.70,
        min_tracking_confidence: float = 0.70,
        output_blendshapes: bool = True,
    ) -> None:
        self.model_path = Path(model_path)
        self.max_faces = max_faces
        self.min_face_detection_confidence = min_face_detection_confidence
        self.min_face_presence_confidence = min_face_presence_confidence
        self.min_tracking_confidence = min_tracking_confidence
        self.output_blendshapes = output_blendshapes
        self._landmarker: FaceLandmarker | None = None
        self._last_timestamp_ms = -1
        self._frame_id = 0

    @property
    def is_ready(self) -> bool:
        return self._landmarker is not None

    def initialize(self) -> None:
        ensure_model_exists(self.model_path)
        options = FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(self.model_path)),
            running_mode=RunningMode.VIDEO,
            num_faces=self.max_faces,
            min_face_detection_confidence=self.min_face_detection_confidence,
            min_face_presence_confidence=self.min_face_presence_confidence,
            min_tracking_confidence=self.min_tracking_confidence,
            output_face_blendshapes=self.output_blendshapes,
            output_facial_transformation_matrixes=False,
        )
        try:
            self._landmarker = FaceLandmarker.create_from_options(options)
        except Exception as exc:  # noqa: BLE001
            raise ModelNotFoundError(
                "The Reaction Paper AI model could not be loaded.\n\n"
                "Please verify that the required Face Landmarker\n"
                "model is available.\n\n"
                f"Details: {exc}"
            ) from exc
        self._last_timestamp_ms = -1
        self._frame_id = 0
        logger.info("FaceLandmarker ready (%s)", self.model_path)

    def reconfigure_max_faces(self, max_faces: int) -> None:
        """Close and reinitialize the landmarker with a new face cap."""
        if max_faces < 1:
            raise ValueError("max_faces must be at least 1")
        self.close()
        self.max_faces = int(max_faces)
        self.initialize()

    def close(self) -> None:
        if self._landmarker is not None:
            try:
                self._landmarker.close()
            except Exception:  # noqa: BLE001
                logger.exception("Error while closing FaceLandmarker")
            self._landmarker = None
            self._last_timestamp_ms = -1

    @staticmethod
    def _landmarks_from_mp(face: object) -> tuple[LandmarkPoint, ...]:
        return tuple(
            LandmarkPoint(x=float(lm.x), y=float(lm.y), z=float(getattr(lm, "z", 0.0)))
            for lm in face
        )

    def detect(self, rgb_frame: np.ndarray, timestamp_ms: int) -> FaceDetectionOutput:
        if self._landmarker is None:
            raise FaceDetectionError("FaceDetector is not initialized")

        # MediaPipe requires strictly increasing timestamps in VIDEO mode.
        if timestamp_ms <= self._last_timestamp_ms:
            timestamp_ms = self._last_timestamp_ms + 1
        self._last_timestamp_ms = timestamp_ms

        if rgb_frame is None or rgb_frame.size == 0:
            raise FaceDetectionError("Empty frame provided to FaceDetector")

        # Ensure contiguous RGB uint8 buffer.
        if not rgb_frame.flags["C_CONTIGUOUS"]:
            rgb_frame = np.ascontiguousarray(rgb_frame)

        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        try:
            result = self._landmarker.detect_for_video(mp_image, timestamp_ms)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Face inference failed: %s", exc)
            raise FaceDetectionError(f"Face inference failed: {exc}") from exc

        face_count = len(result.face_landmarks) if result.face_landmarks else 0
        if face_count == 0:
            return FaceDetectionOutput(face_count=0)

        self._frame_id += 1
        timestamp_s = timestamp_ms / 1000.0
        faces: list[FaceObservation] = []

        for index, face in enumerate(result.face_landmarks):
            landmarks = self._landmarks_from_mp(face)
            blendshapes: dict[str, float] = {}
            if (
                self.output_blendshapes
                and result.face_blendshapes
                and index < len(result.face_blendshapes)
            ):
                blendshapes = blendshapes_to_dict(result.face_blendshapes[index])
            faces.append(
                FaceObservation.from_landmarks(
                    landmarks=landmarks,
                    blendshapes=blendshapes,
                    frame_id=self._frame_id,
                    timestamp=timestamp_s,
                )
            )

        primary = faces[0]
        landmarks = primary.landmarks
        bounding_box = primary.bounding_box
        blendshapes = dict(primary.blendshapes)

        return FaceDetectionOutput(
            face_count=face_count,
            landmarks=landmarks,
            bounding_box=bounding_box,
            blendshapes=blendshapes,
            faces=tuple(faces),
        )
