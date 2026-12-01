#!/usr/bin/env python3
"""Prepare Windows resources (ICO) and report music bundling policy."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_ICO = ROOT / "windows_build" / "resources" / "app_icon.ico"


def _make_ico_from_pillow() -> Path:
    from PIL import Image, ImageDraw

    sizes = [16, 24, 32, 48, 64, 128, 256]
    images: list = []
    for size in sizes:
        img = Image.new("RGBA", (size, size), (15, 23, 42, 255))
        draw = ImageDraw.Draw(img)
        margin = max(1, size // 10)
        # Paper sheet
        draw.rectangle(
            [margin, margin, size - margin, size - margin],
            fill=(248, 250, 252, 255),
            outline=(34, 211, 238, 255),
            width=max(1, size // 32),
        )
        # Simple face frame / camera corners
        c = max(2, size // 5)
        cyan = (34, 211, 238, 255)
        for x0, y0, x1, y1 in (
            (margin * 2, margin * 2, margin * 2 + c, margin * 2),
            (margin * 2, margin * 2, margin * 2, margin * 2 + c),
            (size - margin * 2 - c, margin * 2, size - margin * 2, margin * 2),
            (size - margin * 2, margin * 2, size - margin * 2, margin * 2 + c),
            (margin * 2, size - margin * 2, margin * 2 + c, size - margin * 2),
            (margin * 2, size - margin * 2 - c, margin * 2, size - margin * 2),
            (size - margin * 2 - c, size - margin * 2, size - margin * 2, size - margin * 2),
            (size - margin * 2, size - margin * 2 - c, size - margin * 2, size - margin * 2),
        ):
            draw.line([(x0, y0), (x1, y1)], fill=cyan, width=max(1, size // 48))
        # Smile arc
        box = [size // 3, size // 3, 2 * size // 3, 2 * size // 3]
        draw.arc(box, start=20, end=160, fill=(34, 197, 94, 255), width=max(1, size // 24))
        images.append(img)

    OUT_ICO.parent.mkdir(parents=True, exist_ok=True)
    # Save largest first so multi-resolution ICO embeds all sizes.
    images[-1].save(
        OUT_ICO,
        format="ICO",
        sizes=[(s, s) for s in sizes],
        append_images=images[:-1],
    )
    return OUT_ICO


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--include-music",
        action="store_true",
        help="Note that music will be bundled (requires redistribution rights).",
    )
    args = parser.parse_args()

    ico = _make_ico_from_pillow()
    if not ico.is_file() or ico.stat().st_size < 64:
        print("ERROR: failed to write valid ICO", file=sys.stderr)
        return 1
    print(f"OK icon={ico} size={ico.stat().st_size}")

    music = ROOT / "assets" / "music" / "witch_doctor.mp3"
    if args.include_music:
        print("WARN: music bundling requested — ensure redistribution rights.")
        print(f"music_present={music.is_file()}")
    else:
        print("OK music excluded from default Windows packaging (user-import mode).")
        print(f"local_music_present={music.is_file()} (not required for build)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
