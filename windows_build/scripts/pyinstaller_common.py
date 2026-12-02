"""Shared PyInstaller Analysis helpers for Reaction Paper Windows specs."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def project_root_from_spec(spec_path: Path) -> Path:
    # windows_build/specs/*.spec → repository root
    return Path(spec_path).resolve().parent.parent


def collect_bundle(
    project_root: Path,
    *,
    exclude_music: bool | None = None,
) -> tuple[list, list, list]:
    """Return (datas, binaries, hiddenimports) for Analysis."""
    from PyInstaller.utils.hooks import collect_all, collect_submodules

    if exclude_music is None:
        exclude_music = os.environ.get("RP_EXCLUDE_MUSIC", "1").strip() not in {
            "0",
            "false",
            "False",
            "no",
        }

    datas: list[tuple[str, str]] = []
    binaries: list = []
    hiddenimports: list[str] = []

    assets_dir = project_root / "assets"
    if assets_dir.is_dir():
        if exclude_music:
            for path in assets_dir.rglob("*"):
                if not path.is_file():
                    continue
                if "music" in path.parts and path.suffix.lower() in {
                    ".mp3",
                    ".wav",
                    ".ogg",
                    ".flac",
                    ".m4a",
                }:
                    continue
                rel = path.relative_to(project_root)
                datas.append((str(path), str(rel.parent).replace("\\", "/")))
        else:
            datas.append((str(assets_dir), "assets"))
    else:
        print("WARNING: assets/ missing", file=sys.stderr)

    model_path = project_root / "models" / "face_landmarker.task"
    if model_path.is_file():
        datas.append((str(model_path), "models"))
    else:
        print("WARNING: models/face_landmarker.task missing", file=sys.stderr)

    env_example = project_root / "windows_build" / ".env.windows.example"
    if env_example.is_file():
        datas.append((str(env_example), "."))

    notices = project_root / "windows_build" / "resources" / "THIRD_PARTY_NOTICES.txt"
    if notices.is_file():
        datas.append((str(notices), "."))

    for pkg in ("PySide6", "mediapipe"):
        tmp = collect_all(pkg)
        datas += tmp[0]
        binaries += tmp[1]
        hiddenimports += tmp[2]

    hiddenimports += collect_submodules("mediapipe.tasks")
    hiddenimports += [
        "mediapipe.tasks.python",
        "mediapipe.tasks.python.vision",
        "mediapipe.tasks.python.vision.face_landmarker",
        "mediapipe.tasks.python.vision.drawing_utils",
        "matplotlib",
        "matplotlib.pyplot",
        "matplotlib.backends.backend_agg",
        "mediapipe.tasks.python.components.containers",
        "reportlab",
        "reportlab.pdfgen",
        "PIL",
        "PIL.Image",
        "dotenv",
        "cv2",
        "numpy",
    ]
    return datas, binaries, hiddenimports


EXCLUDES = [
    "tests",
    "pytest",
    "py",
    "_pytest",
    "ruff",
    "pypdf",
    "tkinter",
    # NOTE: do NOT exclude matplotlib. mediapipe.tasks.python.vision.drawing_utils
    # does `import matplotlib.pyplot` at module level, and src.ai.face_detector
    # imports mediapipe.tasks.python.vision, so the frozen app needs it.
    "IPython",
    "notebook",
    "scipy",
    "pandas",
]
