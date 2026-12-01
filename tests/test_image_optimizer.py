"""Tests for image loading and fit modes."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from src.reports.image_optimizer import (
    ImageOptimizerError,
    fit_image,
    load_and_fit,
    load_image,
)
from src.reports.report_config import ReportConfig


def _solid_jpeg(path: Path, color: tuple[int, int, int], size: tuple[int, int] = (80, 60)) -> Path:
    Image.new("RGB", size, color).save(path, format="JPEG")
    return path


def test_load_jpeg_and_png(tmp_path: Path) -> None:
    jpg = _solid_jpeg(tmp_path / "a.jpg", (255, 0, 0))
    png = tmp_path / "b.png"
    Image.new("RGB", (40, 40), (0, 255, 0)).save(png, format="PNG")
    assert load_image(jpg).size == (80, 60)
    assert load_image(png).size == (40, 40)


def test_missing_and_corrupt_rejected(tmp_path: Path) -> None:
    with pytest.raises(ImageOptimizerError):
        load_image(tmp_path / "missing.jpg")
    bad = tmp_path / "bad.jpg"
    bad.write_bytes(b"not-an-image")
    with pytest.raises(ImageOptimizerError):
        load_image(bad)


def test_contain_and_cover_fit(tmp_path: Path) -> None:
    src = load_image(_solid_jpeg(tmp_path / "c.jpg", (10, 10, 10), (200, 100)))
    contained = fit_image(src, 100, 100, mode="contain")
    assert contained.size == (100, 100)
    covered = fit_image(src, 100, 100, mode="cover")
    assert covered.size == (100, 100)


def test_load_and_fit_respects_config_max(tmp_path: Path) -> None:
    big = _solid_jpeg(tmp_path / "big.jpg", (1, 2, 3), (2000, 1000))
    cfg = ReportConfig(max_image_width_px=400, max_image_height_px=400)
    fitted = load_and_fit(big, 120, 120, mode="contain", config=cfg)
    assert fitted.size == (120, 120)
