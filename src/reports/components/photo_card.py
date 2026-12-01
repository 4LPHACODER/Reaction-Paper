"""Photo card drawing for gallery layouts."""

from __future__ import annotations

import io
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from src.reports.image_optimizer import ImageOptimizerError, image_to_jpeg_bytes, load_and_fit
from src.reports.report_config import ReportConfig
from src.reports.report_data import ReportRoundItem

PLACEHOLDER_NO_CONSENT = "PHOTO CAPTURE NOT AUTHORIZED"
PLACEHOLDER_NO_IMAGE = "PHOTO NOT AVAILABLE"


def _frame_photo_area(
    canvas: Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    grayscale: bool,
) -> None:
    canvas.setFillColor(colors.HexColor("#F9FAFB") if not grayscale else colors.HexColor("#F3F4F6"))
    canvas.setStrokeColor(colors.HexColor("#D1D5DB") if not grayscale else colors.grey)
    canvas.setLineWidth(1.2)
    canvas.roundRect(x, y, w, h, 6, stroke=1, fill=1)
    inner_pad = 3
    canvas.setStrokeColor(colors.HexColor("#9CA3AF") if not grayscale else colors.grey)
    canvas.setLineWidth(0.6)
    canvas.roundRect(x + inner_pad, y + inner_pad, w - 2 * inner_pad, h - 2 * inner_pad, 4, stroke=1, fill=0)


def _draw_placeholder_text(
    canvas: Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    *,
    grayscale: bool,
) -> None:
    canvas.setFillColor(colors.HexColor("#E5E7EB") if not grayscale else colors.lightgrey)
    canvas.rect(x + 6, y + 6, w - 12, h - 12, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor("#4B5563") if not grayscale else colors.grey)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.drawCentredString(x + w / 2, y + h / 2, text)


def draw_photo_card(
    canvas: Canvas,
    item: ReportRoundItem,
    *,
    config: ReportConfig,
    x: float,
    y: float,
    width: float,
    height: float,
    grayscale: bool = False,
) -> None:
    photo_h = height * 0.62
    photo_y = y + height - photo_h
    _frame_photo_area(canvas, x, photo_y, width, photo_h, grayscale=grayscale)
    if item.image_available and item.image_path is not None:
        try:
            px = int(width * config.pdf_dpi / 72)
            py = int(photo_h * config.pdf_dpi / 72)
            fitted = load_and_fit(
                Path(item.image_path),
                px,
                py,
                mode=config.image_fit,
                config=config,
            )
            if grayscale:
                fitted = fitted.convert("L").convert("RGB")
            buf = io.BytesIO(image_to_jpeg_bytes(fitted, quality=config.jpeg_quality))
            inset = 5
            canvas.drawImage(
                ImageReader(buf),
                x + inset,
                photo_y + inset,
                width - 2 * inset,
                photo_h - 2 * inset,
                preserveAspectRatio=True,
                anchor="c",
                mask="auto",
            )
        except ImageOptimizerError:
            _draw_placeholder_text(
                canvas,
                x,
                photo_y,
                width,
                photo_h,
                PLACEHOLDER_NO_IMAGE,
                grayscale=grayscale,
            )
    else:
        msg = PLACEHOLDER_NO_CONSENT if not item.image_available else PLACEHOLDER_NO_IMAGE
        _draw_placeholder_text(
            canvas,
            x,
            photo_y,
            width,
            photo_h,
            msg,
            grayscale=grayscale,
        )

    caption_y = photo_y - 12
    canvas.setFillColor(colors.black if not grayscale else colors.grey)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(x + 4, caption_y, f"Round {item.round_number:03d}")
    canvas.setFont("Helvetica", 9)
    expr = item.target_expression.upper()
    status = "Correct" if item.is_correct else "Unsuccessful"
    canvas.drawString(x + 4, caption_y - 14, f"Target: {expr} · {status}")
    if config.include_scores:
        canvas.drawString(x + 4, y + 6, f"Points: {item.total_score}")
