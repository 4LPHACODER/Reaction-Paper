#!/usr/bin/env python3
"""Generate Windows VERSIONINFO resource from src.core.version."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _tuple_version(version: str) -> tuple[int, int, int, int]:
    parts = []
    for chunk in version.replace("-", ".").split("."):
        digits = "".join(c for c in chunk if c.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 4:
        parts.append(0)
    return parts[0], parts[1], parts[2], parts[3]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "windows_build" / "resources" / "version_info.txt",
    )
    args = parser.parse_args()

    from src.core.version import APP_NAME, __version__

    major, minor, patch, build = _tuple_version(__version__)
    # Do not invent company ownership; leave CompanyName empty.
    content = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({major}, {minor}, {patch}, {build}),
    prodvers=({major}, {minor}, {patch}, {build}),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          u'040904B0',
          [
            StringStruct(u'CompanyName', u''),
            StringStruct(u'FileDescription', u'AI-powered facial expression rhythm game'),
            StringStruct(u'FileVersion', u'{__version__}'),
            StringStruct(u'InternalName', u'ReactionPaper'),
            StringStruct(u'LegalCopyright', u''),
            StringStruct(u'OriginalFilename', u'ReactionPaper.exe'),
            StringStruct(u'ProductName', u'{APP_NAME}'),
            StringStruct(u'ProductVersion', u'{__version__}')
          ]
        )
      ]
    ),
    VarFileInfo([VarStruct(u'Translation', [1033, 1200])])
  ]
)
"""
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(content, encoding="utf-8")
    print(f"Wrote {args.output} for version {__version__}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
