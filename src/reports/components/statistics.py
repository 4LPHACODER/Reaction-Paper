"""Performance statistics table drawing."""

from __future__ import annotations

from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle

from src.reports.report_config import ReportConfig
from src.reports.report_data import PerformanceSummary


def statistics_rows(summary: PerformanceSummary, *, config: ReportConfig) -> list[list[str]]:
    if not config.include_statistics:
        return []
    rows: list[list[str]] = [
        ["Metric", "Value"],
        ["Completed rounds", f"{summary.completed_rounds} / {summary.total_rounds}"],
        ["Correct", str(summary.correct_reactions)],
        ["Incorrect", str(summary.incorrect_reactions)],
        ["Timeouts", str(summary.timeout_count)],
    ]
    if summary.success_rate is not None:
        rows.append(["Success rate", f"{summary.success_rate:.1f}%"])
    if summary.average_reaction_time is not None:
        rows.append(["Avg reaction (s)", f"{summary.average_reaction_time:.2f}"])
    if summary.fastest_reaction_time is not None:
        rows.append(["Fastest (s)", f"{summary.fastest_reaction_time:.2f}"])
    rows.append(["Longest streak", str(summary.longest_streak)])
    return rows


def table_style(*, classic: bool, grayscale: bool) -> TableStyle:
    header_bg = colors.lightgrey if grayscale else colors.HexColor("#E0E7FF")
    grid = colors.grey if grayscale else colors.HexColor("#CBD5E1")
    font = "Helvetica-Bold" if classic else "Helvetica"
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), header_bg),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.black if not grayscale else colors.grey),
            ("FONTNAME", (0, 0), (-1, 0), f"{font}-Bold" if classic else "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 9 if classic else 8),
            ("GRID", (0, 0), (-1, -1), 0.5, grid),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ]
    )


def build_statistics_table(
    summary: PerformanceSummary,
    *,
    config: ReportConfig,
    classic: bool = False,
    grayscale: bool = False,
) -> Table | None:
    rows = statistics_rows(summary, config=config)
    if not rows:
        return None
    tbl = Table(rows, colWidths=[140, 120])
    tbl.setStyle(table_style(classic=classic, grayscale=grayscale))
    return tbl
