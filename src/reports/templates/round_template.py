"""Single-round report layout."""

from __future__ import annotations

from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

from src.reports.components.footer import draw_page_footer
from src.reports.components.header import draw_session_header
from src.reports.components.page_layout import PageLayout
from src.reports.components.photo_card import draw_photo_card
from src.reports.components.score_card import draw_round_score_card
from src.reports.report_data import ReportData


def render_round_page(
    data: ReportData,
    output_path: Path,
    *,
    layout: PageLayout,
    config,
    grayscale: bool = False,
) -> Path:
    if not data.rounds:
        raise ValueError("Round report requires at least one round item")
    item = data.rounds[0]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(output_path), pagesize=(layout.page_width, layout.page_height))
    x0 = layout.margin
    y0 = layout.margin
    top = layout.page_height - layout.margin
    draw_session_header(canvas, data, config=config, y_top=top, x_left=x0, grayscale=grayscale)
    card_h = layout.content_height * 0.45
    draw_photo_card(
        canvas,
        item,
        config=config,
        x=x0,
        y=top - y0 - card_h - 80,
        width=layout.content_width,
        height=card_h,
        grayscale=grayscale,
    )
    draw_round_score_card(
        canvas,
        item,
        config=config,
        x=x0,
        y=top - y0 - card_h - 100,
        width=layout.content_width,
        grayscale=grayscale,
    )
    draw_page_footer(
        canvas,
        config=config,
        page_index=1,
        page_total=1,
        x_left=x0,
        y_bottom=y0,
        width=layout.content_width,
        grayscale=grayscale,
    )
    canvas.save()
    return output_path
