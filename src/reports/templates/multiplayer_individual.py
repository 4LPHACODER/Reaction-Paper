"""Individual multiplayer player gallery (A4 photobooth-style)."""

from __future__ import annotations

from pathlib import Path

from src.reports.components.page_layout import PageLayout
from src.reports.multiplayer_report_builder import (
    MultiplayerIndividualReportData,
    individual_as_report_data,
)
from src.reports.multiplayer_report_config import MultiplayerReportConfig
from src.reports.templates.gallery_template import render_gallery


def render_multiplayer_individual(
    data: MultiplayerIndividualReportData,
    output_path: Path,
    *,
    config: MultiplayerReportConfig,
) -> Path:
    layout = config.layout_config()
    page_layout = PageLayout.from_config(layout)
    report_data = individual_as_report_data(data)
    return render_gallery(
        report_data,
        output_path,
        layout=page_layout,
        grayscale=False,
        include_scores=config.include_scores,
        config=layout,
    )
