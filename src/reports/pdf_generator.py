"""Orchestrate template rendering for round and game reports."""

from __future__ import annotations

from pathlib import Path

from src.reports.filename_generator import game_report_filename, round_report_filename
from src.reports.report_config import ReportConfig
from src.reports.report_data import ReportData
from src.reports.templates.base_template import BaseTemplate
from src.reports.templates.classic_template import ClassicTemplate
from src.reports.templates.minimal_template import MinimalTemplate
from src.reports.templates.photobooth_template import PhotoboothTemplate


def _template_for_config(config: ReportConfig) -> BaseTemplate:
    if config.template == "classic":
        return ClassicTemplate(config)
    if config.template == "minimal":
        return MinimalTemplate(config)
    return PhotoboothTemplate(config)


def _default_output_path(data: ReportData, config: ReportConfig) -> Path:
    if data.report_kind == "round" and data.rounds:
        item = data.rounds[0]
        name = round_report_filename(
            round_number=item.round_number,
            target_expression=item.target_expression,
            generated_at=data.completed_at,
        )
        folder = config.reports_dir / "rounds" / f"session_{data.session_id}"
    else:
        name = game_report_filename(generated_at=data.completed_at)
        folder = config.reports_dir / "games" / f"session_{data.session_id}"
    return folder / name


def generate_round_report(
    data: ReportData,
    config: ReportConfig,
    *,
    output_path: Path | None = None,
) -> Path:
    if data.report_kind != "round":
        raise ValueError("Expected round ReportData")
    dest = output_path or _default_output_path(data, config)
    template = _template_for_config(config)
    return template.render(data, dest)


def generate_game_report(
    data: ReportData,
    config: ReportConfig,
    *,
    output_path: Path | None = None,
) -> Path:
    if data.report_kind != "game":
        raise ValueError("Expected game ReportData")
    dest = output_path or _default_output_path(data, config)
    template = _template_for_config(config)
    return template.render(data, dest)
