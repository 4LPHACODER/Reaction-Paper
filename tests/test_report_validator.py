"""PDF validator tests."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from src.reports.report_validator import validate_pdf


def test_validate_good_pdf(tmp_path: Path) -> None:
    path = tmp_path / "ok.pdf"
    c = Canvas(str(path), pagesize=A4)
    c.drawString(72, 720, "Hello Reaction Paper")
    c.save()
    result = validate_pdf(path)
    assert result.is_readable
    assert result.is_a4
    assert result.page_count == 1


def test_validate_missing_file(tmp_path: Path) -> None:
    result = validate_pdf(tmp_path / "nope.pdf")
    assert not result.is_readable
    assert result.errors
