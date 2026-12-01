"""PDF options for competitive multiplayer session reports."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config.settings import PROJECT_ROOT, Settings
from src.reports.report_config import ReportConfig


@dataclass(frozen=True)
class MultiplayerReportConfig:
    enabled: bool = True
    individual_reports: bool = True
    group_report: bool = True
    winner_summary: bool = True
    include_rankings: bool = True
    include_scores: bool = True
    include_reaction_times: bool = True
    include_authorized_images: bool = True
    photos_per_page: int = 4
    margin_mm: float = 12.0
    reports_dir: Path = PROJECT_ROOT / "storage" / "reports" / "multiplayer"
    capture_dir: Path = PROJECT_ROOT / "storage" / "captures" / "multiplayer"

    @classmethod
    def from_settings(cls, settings: Settings) -> MultiplayerReportConfig:
        return cls(
            enabled=settings.multiplayer_pdf_enabled,
            individual_reports=settings.multiplayer_pdf_individual_reports,
            group_report=settings.multiplayer_pdf_group_report,
            winner_summary=settings.multiplayer_pdf_winner_summary,
            include_rankings=settings.multiplayer_pdf_include_rankings,
            include_scores=settings.multiplayer_pdf_include_player_scores,
            include_reaction_times=settings.multiplayer_pdf_include_reaction_times,
            include_authorized_images=settings.multiplayer_pdf_include_authorized_images,
            photos_per_page=settings.multiplayer_pdf_photos_per_page,
            margin_mm=settings.pdf_margin_left_mm,
            reports_dir=settings.multiplayer_pdf_output_dir,
            capture_dir=settings.multiplayer_capture_dir,
        )

    def layout_config(self) -> ReportConfig:
        """Shared ReportLab component styling."""
        return ReportConfig(
            photos_per_page=self.photos_per_page,
            margin_mm=self.margin_mm,
            include_scores=self.include_scores,
            include_face_images=self.include_authorized_images,
            include_face_images_without_consent=False,
        )

    def may_embed_image(self, capture_consent: bool) -> bool:
        if not self.include_authorized_images:
            return False
        return capture_consent
