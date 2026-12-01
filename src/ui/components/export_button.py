"""PDF action button that respects export gating."""

from __future__ import annotations

from PySide6.QtWidgets import QPushButton


class ExportButton(QPushButton):
    """Push button disabled when PDF export is turned off in settings."""

    def __init__(self, text: str, parent: object | None = None) -> None:
        super().__init__(text, parent)
        self._pdf_enabled = False

    def set_pdf_export_enabled(self, enabled: bool) -> None:
        self._pdf_enabled = enabled
        self._apply_state()

    def set_busy(self, busy: bool) -> None:
        self.setProperty("export_busy", busy)
        self._apply_state()

    def _apply_state(self) -> None:
        busy = bool(self.property("export_busy"))
        self.setEnabled(self._pdf_enabled and not busy)
