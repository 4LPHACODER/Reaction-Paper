#!/usr/bin/env python3
"""Download the official MediaPipe Face Landmarker model bundle."""

from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.constants import FACE_LANDMARKER_MODEL_URL  # noqa: E402
from src.core.exceptions import (  # noqa: E402
    ModelDownloadError,
    ModelInvalidError,
    ModelNotFoundError,
)
from src.utils.model_loader import ensure_model_exists, verify_model_loadable  # noqa: E402


def download_face_landmarker(
    destination: Path,
    *,
    force: bool = False,
    verify: bool = True,
    url: str = FACE_LANDMARKER_MODEL_URL,
) -> Path:
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.is_file() and not force:
        print(f"Model already present: {destination}")
        ensure_model_exists(destination)
        if verify:
            verify_model_loadable(destination)
            print("Model verification succeeded.")
        return destination

    tmp_path = destination.with_suffix(destination.suffix + ".partial")
    print(f"Downloading Face Landmarker model...\n  from: {url}\n  to:   {destination}")
    try:
        urllib.request.urlretrieve(url, tmp_path)  # noqa: S310 - official Google URL
    except urllib.error.URLError as exc:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise ModelDownloadError(f"Failed to download model: {exc}") from exc
    except Exception as exc:  # noqa: BLE001
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise ModelDownloadError(f"Unexpected download failure: {exc}") from exc

    tmp_path.replace(destination)
    ensure_model_exists(destination)

    if verify:
        try:
            verify_model_loadable(destination)
        except (ModelInvalidError, ModelNotFoundError):
            destination.unlink(missing_ok=True)
            raise
        print("Model downloaded and verified successfully.")
    else:
        print("Model downloaded successfully (verification skipped).")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description="Download MediaPipe Face Landmarker model")
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "models" / "face_landmarker.task",
        help="Destination path for face_landmarker.task",
    )
    parser.add_argument("--force", action="store_true", help="Re-download even if present")
    parser.add_argument(
        "--skip-verify",
        action="store_true",
        help="Skip MediaPipe load verification after download",
    )
    args = parser.parse_args()

    try:
        download_face_landmarker(
            args.output,
            force=args.force,
            verify=not args.skip_verify,
        )
    except (ModelDownloadError, ModelInvalidError, ModelNotFoundError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
