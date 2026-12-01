"""Browse previously generated PDF reports (newest first)."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.reports.report_config import ReportConfig
from src.reports.report_exporter import export_report
from src.reports.report_repository import ReportRepository
from src.ui.components.report_card import ReportCard


class ReportHistoryScreen(QWidget):
    back_requested = Signal()
    preview_requested = Signal(str)

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        config = ReportConfig.from_settings(settings)
        self._repository = ReportRepository(config.reports_dir, config.metadata_dir)
        self._pdf_enabled = settings.enable_pdf_export

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        title = QLabel("Report History")
        title.setObjectName("AppTitle")
        root.addWidget(title)

        self._empty_label = QLabel("No reports yet.")
        self._empty_label.setObjectName("Muted")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._empty_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._list_host = QWidget()
        self._list_layout = QVBoxLayout(self._list_host)
        self._list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self._list_host)
        root.addWidget(scroll, stretch=1)

        back = QPushButton("Back")
        back.clicked.connect(self.back_requested.emit)
        root.addWidget(back)

        self.refresh()

    def refresh(self) -> None:
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        records = self._repository.list_all_metadata()
        self._empty_label.setVisible(not records)
        for record in records:
            card = ReportCard(record)
            card.setEnabled(self._pdf_enabled)
            card.preview_requested.connect(self._on_preview)
            card.download_requested.connect(self._on_download)
            card.delete_requested.connect(self._on_delete)
            self._list_layout.addWidget(card)

    def _meta_path_for(self, report_id: UUID) -> Path | None:
        meta = self._repository.load_metadata(report_id)
        if meta is None:
            return None
        raw = meta.get("pdf_path")
        return Path(raw) if raw else None

    def _on_preview(self, report_id: UUID) -> None:
        if not self._pdf_enabled:
            return
        path = self._meta_path_for(report_id)
        if path is None or not path.is_file():
            QMessageBox.warning(self, "Preview", "Report file not found.")
            return
        self.preview_requested.emit(str(path))

    def _on_download(self, report_id: UUID) -> None:
        if not self._pdf_enabled:
            return
        path = self._meta_path_for(report_id)
        if path is None or not path.is_file():
            QMessageBox.warning(self, "Download", "Report file not found.")
            return
        dest, _ = QFileDialog.getSaveFileName(self, "Save report", path.name, "PDF files (*.pdf)")
        if not dest:
            return
        try:
            export_report(path, Path(dest))
            QMessageBox.information(self, "Download", "Report saved.")
        except OSError as exc:
            QMessageBox.warning(self, "Download", str(exc))

    def _on_delete(self, report_id: UUID) -> None:
        if not self._pdf_enabled:
            return
        answer = QMessageBox.question(
            self,
            "Delete report",
            "Remove this report and its metadata?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        if self._repository.delete_report(report_id):
            self.refresh()
        else:
            QMessageBox.warning(self, "Delete", "Could not delete report.")
