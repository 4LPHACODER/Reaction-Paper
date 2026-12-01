"""Report header drawing helpers."""

from __future__ import annotations

from reportlab.lib import colors
from reportlab.pdfgen.canvas import Canvas

from src.reports.report_config import ReportConfig
from src.reports.report_data import ReportData


def _hex_color(value: str, fallback: str = "#333333") -> colors.Color:
    raw = (value or fallback).lstrip("#")
    if len(raw) != 6:
        return colors.HexColor(fallback)
    return colors.HexColor(f"#{raw}")


def _draw_accent_bar(
    canvas: Canvas,
    *,
    x_left: float,
    y: float,
    width: float,
    primary: colors.Color,
    grayscale: bool,
) -> None:
    bar_height = 4
    canvas.setFillColor(colors.lightgrey if grayscale else primary)
    canvas.rect(x_left, y, max(width, 160), bar_height, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor("#E5E7EB") if not grayscale else colors.lightgrey)
    canvas.rect(x_left, y - 2, max(width, 160), 1, stroke=0, fill=1)


def draw_branding_header(
    canvas: Canvas,
    *,
    config: ReportConfig,
    y_top: float,
    x_left: float,
    width: float,
    grayscale: bool = False,
) -> float:
    title = "REACTION PAPER"
    tagline = "Your Face. Your Reactions. Your Score."
    primary = colors.grey if grayscale else _hex_color(config.primary_color)
    canvas.setFillColor(primary)
    canvas.setFont("Helvetica-Bold", 20)
    canvas.drawString(x_left, y_top, title)
    canvas.setFont("Helvetica", 10)
    canvas.setFillColor(colors.HexColor("#6B7280") if not grayscale else colors.grey)
    canvas.drawString(x_left, y_top - 18, tagline)
    bar_y = y_top - 28
    _draw_accent_bar(
        canvas,
        x_left=x_left,
        y=bar_y,
        width=width,
        primary=primary,
        grayscale=grayscale,
    )
    return bar_y - 12


def draw_session_header(
    canvas: Canvas,
    data: ReportData,
    *,
    config: ReportConfig,
    y_top: float,
    x_left: float,
    grayscale: bool = False,
) -> float:
    y = draw_branding_header(
        canvas,
        config=config,
        y_top=y_top,
        x_left=x_left,
        width=0,
        grayscale=grayscale and not config.include_branding,
    )
    if not config.include_branding and grayscale:
        y = y_top
    canvas.setFillColor(colors.black if not grayscale else colors.grey)
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawString(x_left, y, data.player_name)
    canvas.setFont("Helvetica", 10)
    meta = f"{data.difficulty.title()} · {data.completed_at.strftime('%Y-%m-%d %H:%M')}"
    canvas.setFillColor(colors.HexColor("#4B5563") if not grayscale else colors.grey)
    canvas.drawString(x_left, y - 16, meta)
    return y - 32
