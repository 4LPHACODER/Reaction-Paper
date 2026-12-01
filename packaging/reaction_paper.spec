# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec: Reaction Paper onedir bundle (Linux/Windows)."""

from __future__ import annotations

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules

# PyInstaller sets SPECPATH to the directory that contains this .spec file (packaging/).
SPECPATH = Path(SPECPATH)  # noqa: F821  # type: ignore[name-defined]
PROJECT_ROOT = SPECPATH.parent

block_cipher = None

datas: list[tuple[str, str]] = []
binaries: list[tuple[str, str, str]] = []
hiddenimports: list[str] = []

# --- bundled read-only assets ---
assets_dir = PROJECT_ROOT / "assets"
if assets_dir.is_dir():
    datas.append((str(assets_dir), "assets"))
else:
    print("WARNING: assets/ directory missing; UI assets will be absent.", file=sys.stderr)

model_path = PROJECT_ROOT / "models" / "face_landmarker.task"
if model_path.is_file():
    datas.append((str(model_path), "models"))
else:
    print(
        "WARNING: models/face_landmarker.task not found — run scripts/download_models.py",
        file=sys.stderr,
    )

# Ship default env templates only (never .env with secrets).
for env_name in (".env.production.example",):
    env_example = PROJECT_ROOT / env_name
    if env_example.is_file():
        datas.append((str(env_example), "."))

# --- PySide6 (Qt plugins, translations, etc.) ---
for pkg in ("PySide6",):
    tmp = collect_all(pkg)
    datas += tmp[0]
    binaries += tmp[1]
    hiddenimports += tmp[2]

# --- MediaPipe task runtime ---
for pkg in ("mediapipe",):
    tmp = collect_all(pkg)
    datas += tmp[0]
    binaries += tmp[1]
    hiddenimports += tmp[2]

hiddenimports += collect_submodules("mediapipe.tasks")
hiddenimports += [
    "mediapipe.tasks.python",
    "mediapipe.tasks.python.vision",
    "mediapipe.tasks.python.vision.face_landmarker",
    "mediapipe.tasks.python.components.containers",
    "reportlab",
    "reportlab.pdfgen",
    "PIL",
    "PIL.Image",
    "dotenv",
]

excludes = [
    "tests",
    "pytest",
    "py",
    "_pytest",
    "ruff",
    "pypdf",
    "tkinter",
    "matplotlib",
    "IPython",
    "notebook",
    "scipy",
    "pandas",
]

a = Analysis(  # noqa: F821  # type: ignore[name-defined]
    [str(PROJECT_ROOT / "main.py")],
    pathex=[str(PROJECT_ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)  # noqa: F821  # type: ignore[name-defined]

exe = EXE(  # noqa: F821  # type: ignore[name-defined]
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ReactionPaper",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(  # noqa: F821  # type: ignore[name-defined]
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ReactionPaper",
)