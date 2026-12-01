"""Helpers for verifying the Face Landmarker model asset."""

from __future__ import annotations

import contextlib
from pathlib import Path

from src.core.exceptions import ModelInvalidError, ModelNotFoundError

_MODEL_MISSING_MESSAGE = (
    "The Reaction Paper AI model could not be loaded.\n\n"
    "Please verify that the required Face Landmarker\n"
    "model is available.\n\n"
    "Expected file: models/face_landmarker.task\n"
    "Dev fix: python scripts/download_models.py"
)


def ensure_model_exists(model_path: Path) -> Path:
    path = Path(model_path)
    if not path.is_file():
        raise ModelNotFoundError(f"{_MODEL_MISSING_MESSAGE}\n\nMissing path: {path}")
    if path.stat().st_size < 1000:
        raise ModelInvalidError(
            f"{_MODEL_MISSING_MESSAGE}\n\nModel file looks invalid: {path}"
        )
    return path.resolve()


def verify_model_loadable(model_path: Path) -> None:
    """Attempt a lightweight Face Landmarker construction to verify the model."""
    path = ensure_model_exists(model_path)

    try:
        from mediapipe.tasks.python.core import base_options as base_options_module
        from mediapipe.tasks.python.vision import face_landmarker as face_landmarker_module
        from mediapipe.tasks.python.vision.core import vision_task_running_mode
    except ImportError as exc:  # pragma: no cover - environment issue
        raise ModelInvalidError("mediapipe is not installed") from exc

    BaseOptions = base_options_module.BaseOptions
    FaceLandmarker = face_landmarker_module.FaceLandmarker
    FaceLandmarkerOptions = face_landmarker_module.FaceLandmarkerOptions
    RunningMode = vision_task_running_mode.VisionTaskRunningMode

    options = FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(path)),
        running_mode=RunningMode.IMAGE,
        num_faces=1,
        output_face_blendshapes=True,
    )
    landmarker = None
    try:
        landmarker = FaceLandmarker.create_from_options(options)
    except Exception as exc:  # noqa: BLE001 - convert to domain error
        raise ModelInvalidError(
            f"{_MODEL_MISSING_MESSAGE}\n\nUnable to initialize: {exc}"
        ) from exc
    finally:
        if landmarker is not None:
            with contextlib.suppress(Exception):
                landmarker.close()
