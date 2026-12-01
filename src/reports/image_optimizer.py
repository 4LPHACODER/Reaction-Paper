"""Load, orient, and fit capture images for PDF embedding."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from src.reports.report_config import ReportConfig


class ImageOptimizerError(Exception):
    """Raised when an image cannot be loaded or processed."""


def load_image(path: Path | str | None) -> Image.Image:
    if path is None:
        raise ImageOptimizerError("Image path is missing")
    p = Path(path)
    if not p.is_file():
        raise ImageOptimizerError(f"Image not found: {p}")
    try:
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im)
            return im.convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageOptimizerError(f"Corrupt or unsupported image: {p}") from exc


def fit_image(
    image: Image.Image,
    box_width: int,
    box_height: int,
    *,
    mode: str = "cover",
) -> Image.Image:
    if box_width <= 0 or box_height <= 0:
        raise ImageOptimizerError("Invalid target box dimensions")
    src_w, src_h = image.size
    if src_w <= 0 or src_h <= 0:
        raise ImageOptimizerError("Invalid source image dimensions")

    scale_cover = max(box_width / src_w, box_height / src_h)
    scale_contain = min(box_width / src_w, box_height / src_h)
    scale = scale_cover if mode == "cover" else scale_contain
    new_w = max(1, int(round(src_w * scale)))
    new_h = max(1, int(round(src_h * scale)))
    resized = image.resize((new_w, new_h), Image.Resampling.LANCZOS)

    if mode == "contain":
        canvas = Image.new("RGB", (box_width, box_height), (32, 32, 32))
        offset_x = (box_width - new_w) // 2
        offset_y = (box_height - new_h) // 2
        canvas.paste(resized, (offset_x, offset_y))
        return canvas

    left = max(0, (new_w - box_width) // 2)
    top = max(0, (new_h - box_height) // 2)
    return resized.crop((left, top, left + box_width, top + box_height))


def load_and_fit(
    path: Path | str | None,
    box_width: int,
    box_height: int,
    *,
    mode: str = "cover",
    config: ReportConfig | None = None,
) -> Image.Image:
    image = load_image(path)
    if config is not None:
        max_w = config.max_image_width_px
        max_h = config.max_image_height_px
        w, h = image.size
        if w > max_w or h > max_h:
            shrink = min(max_w / w, max_h / h)
            image = image.resize(
                (max(1, int(w * shrink)), max(1, int(h * shrink))),
                Image.Resampling.LANCZOS,
            )
    return fit_image(image, box_width, box_height, mode=mode)


def image_to_jpeg_bytes(image: Image.Image, *, quality: int = 85) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()
