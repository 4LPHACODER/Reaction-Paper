"""Generate competitive multiplayer PDF reports."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from src.reports.multiplayer_report_builder import build_multiplayer_reports
from src.reports.multiplayer_report_config import MultiplayerReportConfig
from src.reports.templates.multiplayer_gallery import render_multiplayer_gallery
from src.reports.templates.multiplayer_individual import render_multiplayer_individual
from src.reports.templates.multiplayer_summary import render_multiplayer_summary
from src.results.multiplayer_game_result import MultiplayerGameResult


@dataclass(frozen=True)
class MultiplayerReportPaths:
    session_id: UUID
    output_dir: Path
    individual: dict[int, Path]
    group: Path | None
    winner: Path | None

    def as_report_refs(self) -> dict[str, object]:
        return {
            "individual": {str(k): str(v) for k, v in self.individual.items()},
            "group": str(self.group) if self.group is not None else None,
            "winner": str(self.winner) if self.winner is not None else None,
        }

    def report_refs_json(self) -> str:
        return json.dumps(self.as_report_refs())


def session_report_dir(config: MultiplayerReportConfig, session_id: UUID) -> Path:
    return config.reports_dir / f"session_{session_id}"


def generate_multiplayer_reports(
    result: MultiplayerGameResult,
    config: MultiplayerReportConfig,
) -> MultiplayerReportPaths:
    if not config.enabled:
        out_dir = session_report_dir(config, result.session_id)
        return MultiplayerReportPaths(
            session_id=result.session_id,
            output_dir=out_dir,
            individual={},
            group=None,
            winner=None,
        )

    bundle = build_multiplayer_reports(result, config)
    out_dir = session_report_dir(config, result.session_id)
    out_dir.mkdir(parents=True, exist_ok=True)

    individual_paths: dict[int, Path] = {}
    for item in bundle.individual:
        dest = out_dir / f"player_{item.slot_number:03d}_report.pdf"
        render_multiplayer_individual(item, dest, config=config)
        individual_paths[item.slot_number] = dest

    group_path: Path | None = None
    if bundle.group is not None:
        group_path = out_dir / "group_gallery.pdf"
        render_multiplayer_gallery(bundle.group, group_path, config=config)

    winner_path: Path | None = None
    if bundle.winner is not None:
        winner_path = out_dir / "winner_summary.pdf"
        render_multiplayer_summary(bundle.winner, winner_path, config=config)

    return MultiplayerReportPaths(
        session_id=result.session_id,
        output_dir=out_dir,
        individual=individual_paths,
        group=group_path,
        winner=winner_path,
    )


def enqueue_multiplayer_reports(
    result: MultiplayerGameResult,
    config: MultiplayerReportConfig | None = None,
) -> MultiplayerReportPaths:
    """Synchronous entry point for UI or workers (no Qt dependency)."""
    from config.settings import Settings

    resolved = config or MultiplayerReportConfig.from_settings(Settings.load())
    return generate_multiplayer_reports(result, resolved)
