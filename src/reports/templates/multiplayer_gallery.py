"""Group multiplayer gallery with per-player round cards."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.pdfgen.canvas import Canvas

from src.reports.components.footer import draw_page_footer
from src.reports.components.header import draw_branding_header
from src.reports.components.page_layout import PageLayout, gallery_page_count
from src.reports.components.photo_card import draw_photo_card
from src.reports.multiplayer_report_builder import (
    MultiplayerGroupReportData,
    to_report_round_item,
)
from src.reports.multiplayer_report_config import MultiplayerReportConfig
from src.reports.templates.multiplayer_summary import draw_rankings_table


def render_multiplayer_gallery(
    data: MultiplayerGroupReportData,
    output_path: Path,
    *,
    config: MultiplayerReportConfig,
) -> Path:
    layout_cfg = config.layout_config()
    page_layout = PageLayout.from_config(layout_cfg)
    items = list(data.rounds)
    per_page = page_layout.photos_per_page
    page_total = max(1, gallery_page_count(len(items), per_page))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(output_path), pagesize=(page_layout.page_width, page_layout.page_height))

    for page_idx in range(page_total):
        if page_idx > 0:
            canvas.showPage()
        x0 = page_layout.margin
        y0 = page_layout.margin
        content_top = page_layout.page_height - page_layout.margin
        y = draw_branding_header(
            canvas,
            config=layout_cfg,
            y_top=content_top,
            x_left=x0,
            width=page_layout.content_width,
        )
        canvas.setFont("Helvetica-Bold", 12)
        canvas.setFillColor(colors.black)
        canvas.drawString(
            x0,
            y - 8,
            f"Multiplayer session · {data.competition_mode} · {data.difficulty}",
        )
        if page_idx == 0 and config.include_rankings:
            y = draw_rankings_table(
                canvas,
                data.players,
                config=config,
                x=x0,
                y=y - 24,
                width=page_layout.content_width,
            )
        start = page_idx * per_page
        chunk = items[start : start + per_page]
        cols = page_layout.photos_per_row
        cell_w = page_layout.photo_cell_width
        cell_h = page_layout.photo_cell_height
        gap = page_layout.margin / 2
        base_y = y - 10

        for i, item in enumerate(chunk):
            row = i // cols
            col = i % cols
            cx = x0 + col * (cell_w + gap)
            cy = base_y - (row + 1) * cell_h - row * gap
            draw_photo_card(
                canvas,
                to_report_round_item(item),
                config=layout_cfg,
                x=cx,
                y=cy,
                width=cell_w,
                height=cell_h,
            )
            canvas.setFont("Helvetica", 8)
            canvas.drawString(cx + 4, cy - 12, f"P{item.slot_number:03d} · {item.player_name}")

        draw_page_footer(
            canvas,
            config=layout_cfg,
            page_index=page_idx + 1,
            page_total=page_total,
            x_left=x0,
            y_bottom=y0,
            width=page_layout.content_width,
        )

    canvas.save()
    return output_path
