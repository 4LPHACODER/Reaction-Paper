"""Report export helper tests."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from src.reports.report_exporter import export_report


def test_export_ensures_pdf_suffix(tmp_path: Path) -> None:
    src = tmp_path / "src.pdf"
    c = Canvas(str(src), pagesize=A4)
    c.drawString(40, 700, "export")
    c.save()
    dest = tmp_path / "outfolder" / "download"
    out = export_report(src, dest, overwrite=True)
    assert out.suffix == ".pdf"
    assert out.is_file()
    assert out.read_bytes() == src.read_bytes()


def test_export_refuses_existing_without_overwrite(tmp_path: Path) -> None:
    src = tmp_path / "src.pdf"
    Canvas(str(src), pagesize=A4).save()
    dest = tmp_path / "x.pdf"
    dest.write_bytes(b"old")
    try:
        export_report(src, dest, overwrite=False)
        raised = False
    except FileExistsError:
        raised = True
    assert raised
