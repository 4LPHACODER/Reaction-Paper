#!/usr/bin/env python3
"""Inspect a generated Windows PE executable (layout + PE magic)."""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path


def _is_pe(path: Path) -> bool:
    data = path.read_bytes()[:0x1000]
    if len(data) < 0x40 or data[:2] != b"MZ":
        return False
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    if pe_off + 6 > len(data):
        # Read more if needed
        data = path.read_bytes()[: pe_off + 6]
    return data[pe_off : pe_off + 4] == b"PE\0\0"


def _machine(path: Path) -> int | None:
    data = path.read_bytes()[:0x200]
    if data[:2] != b"MZ":
        return None
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    data = path.read_bytes()[: pe_off + 8]
    if data[pe_off : pe_off + 4] != b"PE\0\0":
        return None
    return struct.unpack_from("<H", data, pe_off + 4)[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("exe", type=Path)
    parser.add_argument("--expect-name", default="")
    parser.add_argument("--onedir-root", type=Path, default=None)
    args = parser.parse_args()

    exe = args.exe
    if not exe.is_file():
        print(f"MISSING {exe}", file=sys.stderr)
        return 1
    size = exe.stat().st_size
    if size <= 0:
        print("ERROR: zero-byte executable", file=sys.stderr)
        return 1
    if not _is_pe(exe):
        print("ERROR: not a Windows PE file", file=sys.stderr)
        return 1
    machine = _machine(exe)
    # 0x8664 = AMD64
    if machine not in {0x8664, None}:
        print(f"WARN: unexpected PE machine=0x{machine:x} (expected AMD64 0x8664)")
    elif machine == 0x8664:
        print("OK PE AMD64")
    else:
        print("OK PE (machine undecoded)")

    if args.expect_name and exe.name != args.expect_name:
        print(f"ERROR: expected name {args.expect_name}, got {exe.name}", file=sys.stderr)
        return 1

    print(f"OK exe={exe} size={size}")

    root = args.onedir_root
    if root is not None:
        internal = root / "_internal"
        if not internal.is_dir():
            print(f"ERROR: missing onedir _internal under {root}", file=sys.stderr)
            return 1
        model = internal / "models" / "face_landmarker.task"
        if not model.is_file():
            # Also check beside exe for alternate layouts
            alt = root / "models" / "face_landmarker.task"
            if not alt.is_file():
                print("WARN: face_landmarker.task not found in onedir layout")
            else:
                print(f"OK model={alt}")
        else:
            print(f"OK model={model}")
        print(f"OK onedir_root={root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
