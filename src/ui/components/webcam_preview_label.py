"""Shared webcam preview label styled via global QSS (#WebcamPreview)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget


class WebcamPreviewLabel(QLabel):
    """Camera frame placeholder; colors come from ThemeManager / build_qss."""

    def __init__(
        self,
        placeholder: str = "Start the camera to begin.",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(placeholder, parent)
        self.setObjectName("WebcamPreview")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(640, 480)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)