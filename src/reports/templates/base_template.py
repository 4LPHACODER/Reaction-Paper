"""Abstract base for ReportLab PDF templates."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from src.reports.report_config import ReportConfig
from src.reports.report_data import ReportData


class BaseTemplate(ABC):
    def __init__(self, config: ReportConfig) -> None:
        self.config = config

    @abstractmethod
    def render(self, data: ReportData, output_path: Path) -> Path:
        """Render report data to ``output_path`` and return the path."""
