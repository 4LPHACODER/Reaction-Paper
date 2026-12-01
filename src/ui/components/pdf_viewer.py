"""Embedded PDF viewer with QtPdf fallback to system opener."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

try:
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtPdfWidgets import QPdfView

    _HAS_QTPDF = True
except ImportError:  # pragma: no cover
    _HAS_QTPDF = False
    QPdfDocument = None  # type: ignore[misc, assignment]
    QPdfView = None  # type: ignore[misc, assignment]


class PdfViewerWidget(QWidget):
    page_changed = Signal(int, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._path: Path | None = None
        self._document: object | None = None
        self._page = 0
        self._page_count = 0

        root = QVBoxLayout(self)
        self._status = QLabel("No PDF loaded")
        self._status.setObjectName("Muted")
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._status)

        self._host = QWidget()
        self._host_layout = QVBoxLayout(self._host)
        self._host_layout.setContentsMargins(0, 0, 0, 0)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setWidget(self._host)
        root.addWidget(self._scroll, stretch=1)

        nav = QHBoxLayout()
        self._prev_btn = QPushButton("◀ Page")
        self._next_btn = QPushButton("Page ▶")
        self._page_label = QLabel("—")
        self._zoom_out = QPushButton("−")
        self._zoom_in = QPushButton("+")
        self._open_external = QPushButton("Open in viewer")
        for w in (self._prev_btn, self._page_label, self._next_btn, self._zoom_out, self._zoom_in):
            nav.addWidget(w)
        nav.addStretch(1)
        nav.addWidget(self._open_external)
        root.addLayout(nav)

        self._prev_btn.clicked.connect(self._prev_page)
        self._next_btn.clicked.connect(self._next_page)
        self._zoom_in.clicked.connect(lambda: self._adjust_zoom(1.15))
        self._zoom_out.clicked.connect(lambda: self._adjust_zoom(1 / 1.15))
        self._open_external.clicked.connect(self._open_system_viewer)

        self._pdf_view: QWidget | None = None
        self._zoom_factor = 1.0

    def has_embedded_viewer(self) -> bool:
        return _HAS_QTPDF

    def load(self, path: Path) -> bool:
        self._clear_view()
        self._path = path
        if not path.is_file():
            self._status.setText("Unable to load PDF (file missing).")
            return False
        if _HAS_QTPDF and QPdfDocument is not None and QPdfView is not None:
            doc = QPdfDocument(self)
            err = doc.load(str(path))
            if err != QPdfDocument.Error.None_:
                self._status.setText("Unable to load PDF in embedded viewer.")
                self._open_system_viewer()
                return False
            view = QPdfView(self)
            view.setDocument(doc)
            view.setZoomMode(QPdfView.ZoomMode.CustomZoom)
            view.setZoomFactor(self._zoom_factor)
            self._pdf_view = view
            self._document = doc
            self._page_count = doc.pageCount()
            self._page = 0
            self._host_layout.addWidget(view)
            self._status.setText(path.name)
            self._update_page_label()
            return True
        self._status.setText(f"{path.name} — open externally")
        self._open_system_viewer(silent=True)
        return True

    def _clear_view(self) -> None:
        while self._host_layout.count():
            item = self._host_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._pdf_view = None
        self._document = None

    def _update_page_label(self) -> None:
        total = max(self._page_count, 1)
        self._page_label.setText(f"Page {self._page + 1} / {total}")
        self.page_changed.emit(self._page + 1, total)
        can_nav = _HAS_QTPDF and self._pdf_view is not None and self._page_count > 1
        self._prev_btn.setEnabled(can_nav and self._page > 0)
        self._next_btn.setEnabled(can_nav and self._page < self._page_count - 1)

    def _prev_page(self) -> None:
        if self._page > 0:
            self._page -= 1
            self._navigate_page()

    def _next_page(self) -> None:
        if self._page < self._page_count - 1:
            self._page += 1
            self._navigate_page()

    def _navigate_page(self) -> None:
        if self._pdf_view is not None and hasattr(self._pdf_view, "pageNavigator"):
            nav = self._pdf_view.pageNavigator()
            if nav is not None:
                nav.jump(self._page, QPdfView.ZoomMode.CustomZoom)  # type: ignore[attr-defined]
        self._update_page_label()

    def _adjust_zoom(self, factor: float) -> None:
        self._zoom_factor = max(0.25, min(4.0, self._zoom_factor * factor))
        if self._pdf_view is not None and hasattr(self._pdf_view, "setZoomFactor"):
            self._pdf_view.setZoomFactor(self._zoom_factor)

    def _open_system_viewer(self, *, silent: bool = False) -> None:
        if self._path is None or not self._path.is_file():
            if not silent:
                self._status.setText("No PDF to open.")
            return
        opened = False
        if sys.platform.startswith("linux"):
            for opener in ("xdg-open", "gio", "atril", "evince"):
                if shutil.which(opener):
                    subprocess.Popen([opener, str(self._path)], start_new_session=True)  # noqa: S603
                    opened = True
                    break
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(self._path)], start_new_session=True)  # noqa: S603
            opened = True
        elif sys.platform == "win32":
            import os

            os.startfile(str(self._path))  # noqa: S606
            opened = True
        if not silent:
            self._status.setText(
                "Opened in system viewer." if opened else "No system PDF viewer found."
            )
