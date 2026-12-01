"""A4 page geometry helpers for ReportLab templates."""

from __future__ import annotations

from dataclasses import dataclass

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm

from src.reports.report_config import ReportConfig

A4_WIDTH, A4_HEIGHT = A4


@dataclass(frozen=True)
class PageLayout:
    page_width: float
    page_height: float
    margin: float
    content_width: float
    content_height: float
    photos_per_row: int = 2
    photos_per_page: int = 4

    @property
    def photo_cell_width(self) -> float:
        gap = self.margin / 2
        return (self.content_width - gap) / self.photos_per_row

    @property
    def photo_cell_height(self) -> float:
        rows = max(1, self.photos_per_page // self.photos_per_row)
        gap = self.margin / 2
        header_reserve = 120
        usable = self.content_height - header_reserve
        return (usable - gap * (rows - 1)) / rows

    @classmethod
    def from_config(cls, config: ReportConfig) -> PageLayout:
        margin = config.margin_mm * mm
        return cls(
            page_width=A4_WIDTH,
            page_height=A4_HEIGHT,
            margin=margin,
            content_width=A4_WIDTH - 2 * margin,
            content_height=A4_HEIGHT - 2 * margin,
            photos_per_page=config.photos_per_page,
        )


def gallery_page_count(round_count: int, photos_per_page: int) -> int:
    if round_count <= 0:
        return 0
    return (round_count + photos_per_page - 1) // photos_per_page
