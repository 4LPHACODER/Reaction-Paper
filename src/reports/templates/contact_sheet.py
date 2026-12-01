"""Dense contact-sheet grid of all reaction moments (A4)."""

from __future__ import annotations

import io
import math
from pathlib import Path

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from src.reports.components.footer import draw_page_footer
from src.reports.components.header import draw_session_header
from src.reports.components.page_layout import PageLayout
from src.reports.components.photo_card import _draw_placeholder_text
from src.reports.image_optimizer import ImageOptimizerError, image_to_jpeg_bytes, load_and_fit
from src.reports.report_data import ReportData, ReportMomentItem


def _thumb(
    canvas: Canvas,
    item: ReportMomentItem,
    *,
    config,
    x: float,
    y: float,
    size: float,
) -> None:
    if item.image_available and item.image_path is not None:
        try:
            fitted = load_and_fit(
                Path(item.image_path),
                int(size * config.pdf_dpi / 72),
                int(size * config.pdf_dpi / 72),
                mode="cover",
                config=config,
            )
            buf = io.BytesIO(image_to_jpeg_bytes(fitted, quality=config.jpeg_quality))
            canvas.drawImage(
                ImageReader(buf),
                x,
                y,
                size,
                size,
                preserveAspectRatio=True,
                anchor="c",
                mask="auto",
            )
        except ImageOptimizerError:
            _draw_placeholder_text(
                canvas,
                x,
                y,
                size,
                size,
                "N/A",
                grayscale=False,
            )
    else:
        _draw_placeholder_text(canvas, x, y, size, size, "N/A", grayscale=False)


def render_contact_sheet(
    data: ReportData,
    output_path: Path,
    *,
    layout: PageLayout,
    config,
    cols: int = 4,
    rows: int = 5,
) -> Path:
    moments = list(data.moments)
    per_page = cols * rows
    page_total = max(1, math.ceil(len(moments) / per_page)) if moments else 1
    gap = 6.0
    size = min(
        (layout.content_width - gap * (cols - 1)) / cols,
        (layout.content_height - 140 - gap * (rows - 1)) / rows,
    )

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
        y -= 6
        start = page_idx * per_page
        chunk = moments[start : start + per_page]
        base_y = y - size
        for i, item in enumerate(chunk):
            col = i % cols
            row = i // cols
            cx = x0 + col * (size + gap)
            cy = base_y - row * (size + gap)
            _thumb(canvas, item, config=config, x=cx, y=cy, size=size)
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