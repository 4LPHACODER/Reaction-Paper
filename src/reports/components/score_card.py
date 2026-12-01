"""Score summary drawing helpers."""

from __future__ import annotations

from reportlab.lib import colors
from reportlab.pdfgen.canvas import Canvas

from src.reports.report_config import ReportConfig
from src.reports.report_data import ReportData, ReportRoundItem


def draw_round_score_card(
    canvas: Canvas,
    item: ReportRoundItem,
    *,
    config: ReportConfig,
    x: float,
    y: float,
    width: float,
    grayscale: bool = False,
) -> float:
    if not config.include_scores:
        return y
    canvas.setFillColor(colors.black if not grayscale else colors.grey)
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawString(x, y, "Round score breakdown")
    canvas.setFont("Helvetica", 10)
    lines = [
        f"Base: {item.base_score}",
        f"Speed bonus: {item.speed_bonus}",
        f"Streak bonus: {item.streak_bonus}",
        f"Total: {item.total_score}",
    ]
    cy = y - 16
    for line in lines:
        canvas.drawString(x + 8, cy, line)
        cy -= 14
    return cy - 6


def _hex_color(value: str, fallback: str = "#333333") -> colors.Color:
    raw = (value or fallback).lstrip("#")
    if len(raw) != 6:
        return colors.HexColor(fallback)
    return colors.HexColor(f"#{raw}")


def draw_game_score_banner(
    canvas: Canvas,
    data: ReportData,
    *,
    config: ReportConfig,
    x: float,
    y: float,
    width: float,
    grayscale: bool = False,
) -> float:
    if not config.include_scores:
        return y
    banner_h = 22
    fill = colors.HexColor("#F3F4F6") if grayscale else _hex_color(config.primary_color, "#E0E7FF")
    canvas.setFillColor(fill)
    canvas.setStrokeColor(colors.lightgrey if grayscale else _hex_color(config.secondary_color, "#CBD5E1"))
    canvas.setLineWidth(0.5)
    canvas.roundRect(x, y - banner_h + 6, width, banner_h, 4, stroke=1, fill=1)
    canvas.setFillColor(colors.black if not grayscale else colors.grey)
    canvas.setFont("Helvetica-Bold", 12)
    canvas.drawString(x + 8, y - 10, f"Total score: {data.summary.total_score}")
    return y - 28
