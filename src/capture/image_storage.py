"""Atomic JPEG persistence for reaction captures."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import cv2
import numpy as np

from src.core.enums import ExpressionLabel
from src.utils.path_sandbox import safe_delete_under


def safe_capture_filename(round_number: int, expression: ExpressionLabel) -> str:
    """Build a filesystem-safe capture filename (no player names)."""
    return f"round_{round_number:03d}_{expression.value}.jpg"


def save_jpeg_atomic(path: Path, image: np.ndarray, *, quality: int = 90) -> Path:
    """Write ``image`` as JPEG via a temporary file and atomic replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f"{path.stem}.tmp{path.suffix}"

    if not cv2.imwrite(str(tmp_path), image, [int(cv2.IMWRITE_JPEG_QUALITY), quality]):
        tmp_path.unlink(missing_ok=True)
        raise OSError(f"Failed to write JPEG to {tmp_path}")

    os.replace(tmp_path, path)
    return path


def delete_session_directory(session_dir: Path, *, root: Path | None = None) -> None:
    """Remove a session capture directory if it exists."""
    if not session_dir.is_dir():
        return
    if root is not None:
        safe_delete_under(session_dir, root)
        return
    shutil.rmtree(session_dir)
