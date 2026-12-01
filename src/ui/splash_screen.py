"""Launch splash with real init progress driven by MainWindow."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from config.settings import Settings

try:
    from PySide6.QtSvgWidgets import QSvgWidget
except ImportError:  # pragma: no cover
    QSvgWidget = None  # type: ignore[misc, assignment]


class SplashScreen(QWidget):
    """Startup splash; call ``set_progress`` / ``complete`` from the shell."""

    finished = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._complete = False

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        logo_path = _resolve_logo_path(settings)
        if logo_path is not None and QSvgWidget is not None and logo_path.suffix.lower() == ".svg":
            logo = QSvgWidget(str(logo_path))
            logo.setFixedSize(160, 160)
            layout.addWidget(logo, alignment=Qt.AlignmentFlag.AlignCenter)
        elif logo_path is not None and logo_path.is_file():
            pix = QPixmap(str(logo_path))
            if not pix.isNull():
                logo_label = QLabel()
                logo_label.setPixmap(
                    pix.scaled(
                        160,
                        160,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                layout.addWidget(logo_label, alignment=Qt.AlignmentFlag.AlignCenter)

        title = QLabel(settings.app_name.upper())
        title.setObjectName("HomeTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        tagline = QLabel(settings.app_tagline)
        tagline.setObjectName("HomeTagline")
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline.setWordWrap(True)
        layout.addWidget(tagline)

        self._status = QLabel("Starting…")
        self._status.setObjectName("Muted")
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._status)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        self._progress.setTextVisible(True)
        self._progress.setMinimumWidth(360)
        layout.addWidget(self._progress, alignment=Qt.AlignmentFlag.AlignCenter)

        self._continue = QPushButton("Continue")
        self._continue.setObjectName("PrimaryButton")
        self._continue.setMinimumWidth(220)
        self._continue.setVisible(False)
        self._continue.clicked.connect(self._on_continue)
        layout.addWidget(self._continue, alignment=Qt.AlignmentFlag.AlignCenter)

    def set_progress(self, value: int, message: str | None = None) -> None:
        self._progress.setValue(max(0, min(100, int(value))))
        if message is not None:
            self._status.setText(message)

    def complete(self, message: str = "Ready") -> None:
        self._complete = True
        self._progress.setValue(100)
        self._status.setText(message)
        self._continue.setVisible(True)

    def _on_continue(self) -> None:
        self.finished.emit()


def _resolve_logo_path(settings: Settings) -> Path | None:
    path = Path(settings.app_logo_path)
    if path.is_file():
        return path
    themed = settings.project_root / "assets" / "branding" / (
        "logo_light.svg" if getattr(settings, "ui_theme", "dark") == "light" else "logo_dark.svg"
    )
    if themed.is_file():
        return themed
    fallback = settings.project_root / "assets" / "branding" / "logo.svg"
    return fallback if fallback.is_file() else None