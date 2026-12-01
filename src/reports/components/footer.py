"""Report footer drawing helpers."""

from __future__ import annotations

from reportlab.lib import colors
from reportlab.pdfgen.canvas import Canvas

from src.reports.report_config import ReportConfig


def draw_page_footer(
    canvas: Canvas,
    *,
    config: ReportConfig,
    page_index: int,
    page_total: int,
    x_left: float,
    y_bottom: float,
    width: float,
    grayscale: bool = False,
) -> None:
    canvas.setStrokeColor(colors.lightgrey)
    canvas.line(x_left, y_bottom + 18, x_left + width, y_bottom + 18)
    canvas.setFillColor(colors.grey if grayscale else colors.HexColor("#555555"))
    canvas.setFont("Helvetica", 9)
    if config.include_branding:
        canvas.drawString(x_left, y_bottom, "REACTION PAPER")
    canvas.drawRightString(x_left + width, y_bottom, f"Page {page_index} / {page_total}")
