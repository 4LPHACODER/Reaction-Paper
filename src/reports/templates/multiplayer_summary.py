"""Winner summary and rankings table for multiplayer PDFs."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.pdfgen.canvas import Canvas

from src.reports.components.footer import draw_page_footer
from src.reports.components.header import draw_branding_header
from src.reports.components.page_layout import PageLayout
from src.reports.multiplayer_report_builder import (
    MultiplayerRankingRow,
    MultiplayerWinnerReportData,
)
from src.reports.multiplayer_report_config import MultiplayerReportConfig


def _hex_color(value: str, fallback: str = "#6366F1") -> colors.Color:
    raw = (value or fallback).lstrip("#")
    if len(raw) != 6:
        return colors.HexColor(fallback)
    return colors.HexColor(f"#{raw}")


def draw_rankings_table(
    canvas: Canvas,
    rows: tuple[MultiplayerRankingRow, ...],
    *,
    config: MultiplayerReportConfig,
    x: float,
    y: float,
    width: float,
) -> float:
    if not config.include_rankings:
        return y
    canvas.setFont("Helvetica-Bold", 11)
    canvas.setFillColor(colors.black)
    canvas.drawString(x, y, "Rankings")
    canvas.setFont("Helvetica", 10)
    cy = y - 16
    for row in rows:
        rank = row.rank if row.rank is not None else "—"
        rt = (
            f"{row.average_reaction_time:.2f}s"
            if config.include_reaction_times and row.average_reaction_time is not None
            else "—"
        )
        score_part = f"Score {row.total_score}" if config.include_scores else ""
        canvas.drawString(
            x + 8,
            cy,
            f"#{rank}  {row.player_name}  ·  {score_part}  ·  Correct {row.correct_reactions}  ·  Avg {rt}",
        )
        cy -= 14
    return cy - 6


def render_multiplayer_summary(
    data: MultiplayerWinnerReportData,
    output_path: Path,
    *,
    config: MultiplayerReportConfig,
) -> Path:
    layout_cfg = config.layout_config()
    page_layout = PageLayout.from_config(layout_cfg)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(output_path), pagesize=(page_layout.page_width, page_layout.page_height))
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
    canvas.setFont("Helvetica-Bold", 14)
    canvas.drawString(x0, y - 8, "Multiplayer match summary")
    canvas.setFont("Helvetica", 10)
    canvas.setFillColor(colors.HexColor("#4B5563"))
    canvas.drawString(x0, y - 26, f"Mode: {data.competition_mode} · Difficulty: {data.difficulty}")
    winners = ", ".join(data.winner_names) if data.winner_names else "No winner"
    if data.joint_win and data.winner_names:
        winners = f"{winners} (joint win)"
    celebrate_y = y - 42
    celebrate_h = 26
    accent = _hex_color(getattr(layout_cfg, "primary_color", ""))
    canvas.setFillColor(colors.HexColor("#FEF3C7"))
    canvas.setStrokeColor(accent)
    canvas.setLineWidth(1)
    canvas.roundRect(
        x0,
        celebrate_y - celebrate_h,
        page_layout.content_width,
        celebrate_h,
        5,
        stroke=1,
        fill=1,
    )
    canvas.setFillColor(colors.black)
    canvas.setFont("Helvetica-Bold", 12)
    canvas.drawString(x0 + 10, celebrate_y - celebrate_h + 8, f"Winner: {winners}")
    y = celebrate_y - celebrate_h - 12
    y = draw_rankings_table(
        canvas,
        data.rankings,
        config=config,
        x=x0,
        y=y,
        width=page_layout.content_width,
    )
    draw_page_footer(
        canvas,
        config=layout_cfg,
        page_index=1,
        page_total=1,
        x_left=x0,
        y_bottom=y0,
        width=page_layout.content_width,
    )
    canvas.save()
    return output_path
