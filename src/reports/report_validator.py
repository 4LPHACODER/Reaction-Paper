"""Validate generated PDF readability and A4 geometry."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

A4_WIDTH_PT = 595.28
A4_HEIGHT_PT = 841.89
SIZE_TOLERANCE_PT = 2.0


@dataclass(frozen=True)
class ReportValidationResult:
    path: Path
    page_count: int
    is_readable: bool
    is_a4: bool
    errors: tuple[str, ...] = ()


def validate_pdf(path: Path) -> ReportValidationResult:
    errors: list[str] = []
    if not path.is_file():
        return ReportValidationResult(
            path=path,
            page_count=0,
            is_readable=False,
            is_a4=False,
            errors=("File not found",),
        )
    try:
        reader = PdfReader(str(path))
        page_count = len(reader.pages)
        if page_count == 0:
            errors.append("PDF has no pages")
        is_a4 = True
        for idx, page in enumerate(reader.pages):
            box = page.mediabox
            w = float(box.width)
            h = float(box.height)
            if (
                abs(w - A4_WIDTH_PT) > SIZE_TOLERANCE_PT
                or abs(h - A4_HEIGHT_PT) > SIZE_TOLERANCE_PT
            ):
                is_a4 = False
                errors.append(f"Page {idx + 1} is not A4 ({w:.2f}x{h:.2f})")
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        is_readable = len(text.strip()) > 0
        if not is_readable:
            errors.append("No extractable text")
        return ReportValidationResult(
            path=path,
            page_count=page_count,
            is_readable=is_readable,
            is_a4=is_a4 and page_count > 0,
            errors=tuple(errors),
        )
    except Exception as exc:
        return ReportValidationResult(
            path=path,
            page_count=0,
            is_readable=False,
            is_a4=False,
            errors=(f"Unreadable PDF: {exc}",),
        )
