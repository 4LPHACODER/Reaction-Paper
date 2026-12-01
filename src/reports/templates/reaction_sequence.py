"""Chronological reaction photos grouped by round (A4 paginated)."""

from __future__ import annotations

import io
import math
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from src.reports.components.footer import draw_page_footer
from src.reports.components.header import draw_session_header
from src.reports.components.page_layout import PageLayout
from src.reports.components.photo_card import _draw_placeholder_text
from src.reports.image_optimizer import ImageOptimizerError, image_to_jpeg_bytes, load_and_fit
from src.reports.report_data import ReportData, ReportMomentItem


def _draw_moment_thumb(
    canvas: Canvas,
    item: ReportMomentItem,
    *,
    config,
    x: float,
    y: float,
    w: float,
    h: float,
) -> None:
    canvas.setStrokeColor(colors.HexColor("#D1D5DB"))
    canvas.setFillColor(colors.HexColor("#F9FAFB"))
    canvas.roundRect(x, y, w, h, 4, stroke=1, fill=1)
    if item.image_available and item.image_path is not None:
        try:
            fitted = load_and_fit(
                Path(item.image_path),
                int(w * config.pdf_dpi / 72),
                int(h * config.pdf_dpi / 72),
                mode=config.image_fit,
                config=config,
            )
            buf = io.BytesIO(image_to_jpeg_bytes(fitted, quality=config.jpeg_quality))
            canvas.drawImage(
                ImageReader(buf),
                x + 3,
                y + 3,
                w - 6,
                h - 22,
                preserveAspectRatio=True,
                anchor="c",
                mask="auto",
            )
        except ImageOptimizerError:
            _draw_placeholder_text(canvas, x, y, w, h, "PHOTO NOT AVAILABLE", grayscale=False)
    else:
        _draw_placeholder_text(
            canvas,
            x,
            y,
            w,
            h,
            "PHOTO NOT AVAILABLE",
            grayscale=False,
        )
    canvas.setFillColor(colors.black)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(
        x + 4,
        y + 6,
        f"R{item.round_number:02d} · {item.reason.replace('_', ' ')}",
    )


def render_reaction_sequence(
    data: ReportData,
    output_path: Path,
    *,
    layout: PageLayout,
    config,
) -> Path:
    moments = [m for m in data.moments if m.image_available or m.image_path is not None]
    if not moments:
        moments = list(data.moments)
    per_row = 2
    thumb_w = (layout.content_width - layout.margin / 2) / per_row
    thumb_h = thumb_w * 0.75
    per_page = max(1, int((layout.content_height - 120) / (thumb_h + 10)))
    page_total = max(1, math.ceil(len(moments) / per_page)) if moments else 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(output_path), pagesize=(layout.page_width, layout.page_height))

    for page_idx in range(page_total):
        if page_idx > 0:
            canvas.showPage()
        x0 = layout.margin
        y_top = layout.page_height - layout.margin
        y = draw_session_header(
            canvas,
            data,
            config=config,
            y_top=y_top,
            x_left=x0,
            grayscale=False,
        )
        y -= 8
        canvas.setFont("Helvetica-Bold", 11)
        canvas.drawString(x0, y, "Reaction sequence (chronological)")
        y -= 14
        start = page_idx * per_page
        chunk = moments[start : start + per_page]
        row_y = y
        for i, item in enumerate(chunk):
            col = i % per_row
            row = i // per_row
            cx = x0 + col * (thumb_w + layout.margin / 2)
            cy = row_y - (row + 1) * (thumb_h + 8)
            _draw_moment_thumb(
                canvas,
                item,
                config=config,
                x=cx,
                y=cy,
                w=thumb_w,
                h=thumb_h,
            )
        draw_page_footer(
            canvas,
            config=config,
            page_index=page_idx + 1,
            page_total=page_total,
            x_left=x0,
            y_bottom=layout.margin,
            width=layout.content_width,
            grayscale=False,
        )

    canvas.save()
    return output_path