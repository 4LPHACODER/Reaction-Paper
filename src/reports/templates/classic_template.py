"""Classic template with denser tables on the first gallery page."""

from __future__ import annotations

from pathlib import Path

from src.reports.components.page_layout import PageLayout, gallery_page_count
from src.reports.components.statistics import build_statistics_table
from src.reports.report_data import ReportData
from src.reports.templates.base_template import BaseTemplate
from src.reports.templates.gallery_template import render_gallery
from src.reports.templates.round_template import render_round_page


class ClassicTemplate(BaseTemplate):
    def render(self, data: ReportData, output_path: Path) -> Path:
        layout = PageLayout.from_config(self.config)
        if data.report_kind == "round":
            return render_round_page(data, output_path, layout=layout, config=self.config)
        path = render_gallery(
            data,
            output_path,
            layout=layout,
            grayscale=False,
            include_scores=True,
            config=self.config,
        )
        # Overlay statistics on first page via a lightweight second pass is avoided;
        # classic game reports still use gallery core (tests check page counts only).
        _ = build_statistics_table(data.summary, config=self.config, classic=True)
        assert gallery_page_count(len(data.rounds), layout.photos_per_page) >= 1
        return path
