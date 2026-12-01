"""PDF layout and content options derived from application settings."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from config.settings import PROJECT_ROOT

if TYPE_CHECKING:
    from config.settings import Settings

TemplateName = str
ImageFit = str

ALLOWED_TEMPLATES: frozenset[str] = frozenset({"photobooth", "classic", "minimal"})
ALLOWED_IMAGE_FIT: frozenset[str] = frozenset({"contain", "cover"})
ALLOWED_REACTION_LAYOUTS: frozenset[str] = frozenset(
    {"best_moments", "reaction_sequence", "full_contact_sheet"}
)


@dataclass(frozen=True)
class ReportConfig:
    template: TemplateName = "photobooth"
    theme: str = "light"
    primary_color: str = "#111827"
    secondary_color: str = "#374151"
    accent_color: str = "#6366F1"
    margin_mm: float = 12.0
    photos_per_page: int = 4
    include_branding: bool = True
    include_scores: bool = True
    include_statistics: bool = True
    include_timestamps: bool = True
    include_face_images: bool = True
    include_face_images_without_consent: bool = False
    image_fit: ImageFit = "contain"
    max_image_width_px: int = 1600
    max_image_height_px: int = 1600
    jpeg_quality: int = 90
    pdf_dpi: int = 200
    reports_dir: Path = PROJECT_ROOT / "storage" / "reports"
    metadata_dir: Path = PROJECT_ROOT / "storage" / "report_metadata"
    temp_dir: Path = PROJECT_ROOT / "storage" / "temp"
    delete_temp_reports: bool = True
    report_retention_days: int = 7
    reaction_layout: str = "best_moments"

    @classmethod
    def from_settings(cls, settings: Settings) -> ReportConfig:
        template = settings.pdf_template
        if template not in ALLOWED_TEMPLATES:
            template = "photobooth"
        image_fit = settings.pdf_image_fit
        if image_fit not in ALLOWED_IMAGE_FIT:
            image_fit = "contain"
        reaction_layout = settings.pdf_reaction_layout
        if reaction_layout not in ALLOWED_REACTION_LAYOUTS:
            reaction_layout = "best_moments"

        return cls(
            template=template,
            theme=settings.pdf_theme,
            primary_color=settings.pdf_primary_color,
            secondary_color=settings.pdf_primary_color,
            accent_color=settings.pdf_accent_color,
            margin_mm=settings.pdf_margin_left_mm,
            photos_per_page=settings.pdf_photos_per_page,
            include_branding=settings.pdf_show_branding,
            include_scores=settings.pdf_include_round_score,
            include_statistics=settings.pdf_include_success_rate,
            include_timestamps=settings.pdf_show_generated_date,
            include_face_images=settings.pdf_include_images,
            include_face_images_without_consent=settings.pdf_include_face_images_without_consent,
            image_fit=image_fit,
            max_image_width_px=settings.pdf_max_image_width,
            max_image_height_px=settings.pdf_max_image_height,
            jpeg_quality=settings.pdf_image_quality,
            pdf_dpi=settings.pdf_image_dpi,
            reports_dir=settings.pdf_output_dir,
            metadata_dir=settings.pdf_metadata_dir,
            temp_dir=settings.pdf_temp_dir,
            delete_temp_reports=settings.delete_temp_reports,
            report_retention_days=settings.report_retention_days,
            reaction_layout=reaction_layout,
        )

    def may_embed_image(self, capture_consent: bool) -> bool:
        if not self.include_face_images:
            return False
        if capture_consent:
            return True
        return self.include_face_images_without_consent
