"""Multi-page 2x2 photo gallery layout shared by templates."""

from __future__ import annotations

from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

from src.reports.components.footer import draw_page_footer
from src.reports.components.header import draw_session_header
from src.reports.components.page_layout import PageLayout, gallery_page_count
from src.reports.components.photo_card import draw_photo_card
from src.reports.components.score_card import draw_game_score_banner
from src.reports.report_data import ReportData


def render_gallery(
    data: ReportData,
    output_path: Path,
    *,
    layout: PageLayout,
    grayscale: bool = False,
    include_scores: bool = True,
    config,
) -> Path:
    rounds = list(data.rounds)
    per_page = layout.photos_per_page
    page_total = gallery_page_count(len(rounds), per_page)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(output_path), pagesize=(layout.page_width, layout.page_height))

    for page_idx in range(page_total):
        if page_idx > 0:
            canvas.showPage()
        x0 = layout.margin
        y0 = layout.margin
        content_top = layout.page_height - layout.margin
        y = draw_session_header(
            canvas,
            data,
            config=config,
            y_top=content_top,
            x_left=x0,
            grayscale=grayscale,
        )
        if include_scores and page_idx == 0:
            y = draw_game_score_banner(
                canvas,
                data,
                config=config,
                x=x0,
                y=y - 6,
                width=layout.content_width,
                grayscale=grayscale,
            )
        start = page_idx * per_page
        chunk = rounds[start : start + per_page]
        cols = layout.photos_per_row
        cell_w = layout.photo_cell_width
        cell_h = layout.photo_cell_height
        gap = layout.margin / 2
        base_y = y - 14

        for i, item in enumerate(chunk):
            row = i // cols
            col = i % cols
            cx = x0 + col * (cell_w + gap)
            cy = base_y - (row + 1) * cell_h - row * gap
            draw_photo_card(
                canvas,
                item,
                config=config,
                x=cx,
                y=cy,
                width=cell_w,
                height=cell_h,
                grayscale=grayscale,
            )

        draw_page_footer(
            canvas,
            config=config,
            page_index=page_idx + 1,
            page_total=page_total,
            x_left=x0,
            y_bottom=y0,
            width=layout.content_width,
            grayscale=grayscale,
        )

    canvas.save()
    return output_path
