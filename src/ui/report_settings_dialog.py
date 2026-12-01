"""Per-export PDF layout options (does not change capture consent)."""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QVBoxLayout,
)

from src.reports.report_config import ALLOWED_IMAGE_FIT, ALLOWED_TEMPLATES, ReportConfig


class ReportSettingsDialog(QDialog):
    def __init__(self, config: ReportConfig, parent: object | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Report style")
        self._base = config
        self._result: ReportConfig | None = None

        root = QVBoxLayout(self)
        root.addWidget(QLabel("Template and content toggles (capture consent unchanged)."))

        form = QFormLayout()
        self._template = QComboBox()
        for name in sorted(ALLOWED_TEMPLATES):
            self._template.addItem(name.title(), name)
        idx = self._template.findData(config.template)
        if idx >= 0:
            self._template.setCurrentIndex(idx)

        self._image_fit = QComboBox()
        for name in sorted(ALLOWED_IMAGE_FIT):
            self._image_fit.addItem(name.title(), name)
        fit_idx = self._image_fit.findData(config.image_fit)
        if fit_idx >= 0:
            self._image_fit.setCurrentIndex(fit_idx)

        self._include_scores = QCheckBox("Include scores")
        self._include_scores.setChecked(config.include_scores)
        self._include_statistics = QCheckBox("Include statistics")
        self._include_statistics.setChecked(config.include_statistics)
        self._include_timestamps = QCheckBox("Include timestamps")
        self._include_timestamps.setChecked(config.include_timestamps)
        self._include_branding = QCheckBox("Include branding")
        self._include_branding.setChecked(config.include_branding)
        self._include_faces = QCheckBox("Include face images (when consented)")
        self._include_faces.setChecked(config.include_face_images)

        form.addRow("Template", self._template)
        form.addRow("Image fit", self._image_fit)
        form.addRow(self._include_scores)
        form.addRow(self._include_statistics)
        form.addRow(self._include_timestamps)
        form.addRow(self._include_branding)
        form.addRow(self._include_faces)
        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _accept(self) -> None:
        self._result = replace(
            self._base,
            template=self._template.currentData(),
            image_fit=self._image_fit.currentData(),
            include_scores=self._include_scores.isChecked(),
            include_statistics=self._include_statistics.isChecked(),
            include_timestamps=self._include_timestamps.isChecked(),
            include_branding=self._include_branding.isChecked(),
            include_face_images=self._include_faces.isChecked(),
        )
        self.accept()

    def selected_config(self) -> ReportConfig | None:
        return self._result
