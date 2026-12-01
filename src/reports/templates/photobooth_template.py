"""Default photobooth-style A4 portrait template."""

from __future__ import annotations

from pathlib import Path

from src.reports.components.page_layout import PageLayout
from src.reports.report_data import ReportData
from src.reports.templates.base_template import BaseTemplate
from src.reports.templates.contact_sheet import render_contact_sheet
from src.reports.templates.gallery_template import render_gallery
from src.reports.templates.reaction_sequence import render_reaction_sequence
from src.reports.templates.round_template import render_round_page


class PhotoboothTemplate(BaseTemplate):
    def render(self, data: ReportData, output_path: Path) -> Path:
        layout = PageLayout.from_config(self.config)
        if data.report_kind == "round":
            return render_round_page(data, output_path, layout=layout, config=self.config)
        layout_name = self.config.reaction_layout
        if layout_name == "reaction_sequence" and data.moments:
            return render_reaction_sequence(
                data, output_path, layout=layout, config=self.config
            )
        if layout_name == "full_contact_sheet" and data.moments:
            return render_contact_sheet(data, output_path, layout=layout, config=self.config)
        return render_gallery(
            data,
            output_path,
            layout=layout,
            grayscale=False,
            include_scores=self.config.include_scores,
            config=self.config,
        )
