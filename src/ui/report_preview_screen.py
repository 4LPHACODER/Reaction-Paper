"""Full-screen PDF preview with export and regeneration actions."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtGui import QPageLayout, QPageSize
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.reports.download_filename import face_reaction_pdf_filename
from src.reports.report_config import ReportConfig
from src.reports.report_exporter import export_report
from src.ui.components.pdf_viewer import PdfViewerWidget
from src.ui.report_settings_dialog import ReportSettingsDialog


class ReportPreviewScreen(QWidget):
    back_requested = Signal()
    regenerate_requested = Signal(object)
    delete_requested = Signal(str)
    template_change_requested = Signal(object)

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._config = ReportConfig.from_settings(settings)
        self._path: Path | None = None
        self._pdf_enabled = settings.enable_pdf_export
        self._enhanced = settings.enable_enhanced_pdf_preview

        root = QVBoxLayout(self)
        margins = 16 if self._enhanced else 16
        root.setContentsMargins(margins, margins, margins, margins)
        root.setSpacing(12 if self._enhanced else 8)

        self._chrome = QFrame()
        self._chrome.setObjectName("ReportPreviewChrome" if self._enhanced else "")
        chrome_layout = QVBoxLayout(self._chrome)
        chrome_layout.setContentsMargins(12, 10, 12, 10)
        chrome_layout.setSpacing(4)
        self._title = QLabel("Report preview")
        self._title.setObjectName("AppTitle")
        self._template_label = QLabel("")
        self._template_label.setObjectName("ReportPreviewTemplate")
        self._file_label = QLabel("")
        self._file_label.setObjectName("Muted")
        chrome_layout.addWidget(self._title)
        if self._enhanced:
            chrome_layout.addWidget(self._template_label)
            chrome_layout.addWidget(self._file_label)
        root.addWidget(self._chrome)

        self._viewer = PdfViewerWidget()
        root.addWidget(self._viewer, stretch=1)

        row = QHBoxLayout()
        row.setSpacing(10 if self._enhanced else 6)
        actions = (
            ("Download", self._download, True),
            ("Save As…", self._save_as, True),
            ("Print", self._print, True),
            ("Open", self._open_external, True),
            ("Change template", self._change_template, True),
            ("Regenerate", self._regenerate, True),
            ("Delete", self._delete, False),
            ("Back", self.back_requested.emit, False),
        )
        for label, slot, pdf_action in actions:
            btn = QPushButton(label)
            if pdf_action:
                btn.setProperty("pdf_action", True)
            if label in {"Download", "Regenerate"} and self._enhanced:
                btn.setObjectName("PrimaryButton")
            if label == "Delete":
                btn.setObjectName("DangerButton")
            btn.clicked.connect(slot)
            row.addWidget(btn)
        root.addLayout(row)
        self._apply_pdf_gates()

    def _apply_pdf_gates(self) -> None:
        for btn in self.findChildren(QPushButton):
            if btn.property("pdf_action"):
                btn.setEnabled(self._pdf_enabled)

    def set_pdf_path(self, path: str | Path | None) -> None:
        self._path = Path(path) if path else None
        if self._path is None:
            self._title.setText("Report preview")
            self._template_label.setText("")
            self._file_label.setText("")
            return
        self._title.setText("Report preview")
        if self._enhanced:
            self._template_label.setText(f"Template: {self._config.template.title()}")
            self._file_label.setText(self._path.name)
        else:
            self._title.setText(self._path.name)
        self._viewer.load(self._path)

    def set_report_config(self, config: ReportConfig) -> None:
        self._config = config
        if self._path is not None and self._enhanced:
            self._template_label.setText(f"Template: {config.template.title()}")

    def _require_path(self) -> Path | None:
        if self._path is None or not self._path.is_file():
            QMessageBox.warning(self, "Report", "No PDF loaded.")
            return None
        return self._path

    def _download(self) -> None:
        path = self._require_path()
        if path is None:
            return
        suggested = face_reaction_pdf_filename(None)
        dest, _ = QFileDialog.getSaveFileName(
            self,
            "Download Reaction Paper",
            suggested,
            "PDF files (*.pdf)",
        )
        if not dest:
            return
        try:
            saved = export_report(path, Path(dest), overwrite=True)
            QMessageBox.information(self, "Download", f"Saved to {saved}")
        except OSError as exc:
            QMessageBox.warning(self, "Download", str(exc))

    def _save_as(self) -> None:
        path = self._require_path()
        if path is None:
            return
        suggested = face_reaction_pdf_filename(None)
        dest, _ = QFileDialog.getSaveFileName(
            self, "Save report", suggested, "PDF files (*.pdf)"
        )
        if not dest:
            return
        try:
            export_report(path, Path(dest), overwrite=True)
            QMessageBox.information(self, "Save As", "Report saved.")
        except OSError as exc:
            QMessageBox.warning(self, "Save As", str(exc))

    def _print(self) -> None:
        path = self._require_path()
        if path is None:
            return
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setPageOrientation(QPageLayout.Orientation.Portrait)
        dialog = QPrintDialog(printer, self)
        if dialog.exec() != QPrintDialog.DialogCode.Accepted:
            return
        if self._viewer.has_embedded_viewer():
            QMessageBox.information(
                self,
                "Print",
                "Use your system PDF viewer for best print output, or save a copy first.",
            )
        else:
            self._viewer._open_system_viewer()  # noqa: SLF001

    def _open_external(self) -> None:
        if self._require_path() is None:
            return
        self._viewer._open_system_viewer()  # noqa: SLF001

    def _change_template(self) -> None:
        dialog = ReportSettingsDialog(self._config, self)
        if dialog.exec() != ReportSettingsDialog.DialogCode.Accepted:
            return
        chosen = dialog.selected_config()
        if chosen is not None:
            self._config = chosen
            self.template_change_requested.emit(chosen)

    def _regenerate(self) -> None:
        self.regenerate_requested.emit(self._config)

    def _delete(self) -> None:
        if self._path is None:
            return
        answer = QMessageBox.question(
            self,
            "Delete",
            "Delete this report file from disk?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.delete_requested.emit(str(self._path))