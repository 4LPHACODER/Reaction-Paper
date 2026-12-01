"""Minimal grayscale ink-light template."""

from __future__ import annotations

from pathlib import Path

from src.reports.components.page_layout import PageLayout
from src.reports.report_data import ReportData
from src.reports.templates.base_template import BaseTemplate
from src.reports.templates.gallery_template import render_gallery
from src.reports.templates.round_template import render_round_page


class MinimalTemplate(BaseTemplate):
    def render(self, data: ReportData, output_path: Path) -> Path:
        layout = PageLayout.from_config(self.config)
        grayscale = True
        if data.report_kind == "round":
            return render_round_page(
                data, output_path, layout=layout, config=self.config, grayscale=grayscale
            )
        return render_gallery(
            data,
            output_path,
            layout=layout,
            grayscale=grayscale,
            include_scores=False,
            config=self.config,
        )
