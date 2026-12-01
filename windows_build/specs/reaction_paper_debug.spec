# -*- mode: python ; coding: utf-8 -*-
"""Reaction Paper Windows debug onedir (console enabled)."""

from __future__ import annotations

import sys
from pathlib import Path

SPECPATH = Path(SPECPATH)  # noqa: F821
PROJECT_ROOT = SPECPATH.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "windows_build" / "scripts"))

from pyinstaller_common import EXCLUDES, collect_bundle  # noqa: E402

block_cipher = None
datas, binaries, hiddenimports = collect_bundle(PROJECT_ROOT)

icon = PROJECT_ROOT / "windows_build" / "resources" / "app_icon.ico"
version_info = PROJECT_ROOT / "windows_build" / "resources" / "version_info.txt"
manifest = PROJECT_ROOT / "windows_build" / "resources" / "application.manifest"
hooks = PROJECT_ROOT / "windows_build" / "hooks"
runtime_hook = hooks / "runtime_hook.py"

a = Analysis(  # noqa: F821
    [str(PROJECT_ROOT / "main.py")],
    pathex=[str(PROJECT_ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[str(hooks)],
    hooksconfig={},
    runtime_hooks=[str(runtime_hook)] if runtime_hook.is_file() else [],
    excludes=EXCLUDES,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)  # noqa: F821

exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ReactionPaper_Debug",
    debug=True,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icon) if icon.is_file() else None,
    version=str(version_info) if version_info.is_file() else None,
    manifest=str(manifest) if manifest.is_file() else None,
    uac_admin=False,
)

coll = COLLECT(  # noqa: F821
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ReactionPaper_Debug",
)
