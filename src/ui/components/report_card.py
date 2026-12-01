"""Metadata summary card for report history lists."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import UUID

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


class ReportCard(QFrame):
    preview_requested = Signal(UUID)
    download_requested = Signal(UUID)
    delete_requested = Signal(UUID)

    def __init__(self, record: dict[str, Any], parent: object | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._report_id = UUID(record["report_id"])
        self._pdf_path = Path(record.get("pdf_path", ""))

        layout = QHBoxLayout(self)
        info = QVBoxLayout()
        kind = record.get("report_kind", "report").title()
        saved = record.get("saved_at", "—")
        snapshot = record.get("snapshot") or {}
        player = snapshot.get("player_name", "—")
        info.addWidget(QLabel(f"{kind} · {player}"))
        info.addWidget(QLabel(f"Saved {saved}"))
        pdf_ok = self._pdf_path.is_file()
        status = QLabel("Ready" if pdf_ok else "Missing file")
        status.setObjectName("StatusOk" if pdf_ok else "StatusWarn")
        info.addWidget(status)
        layout.addLayout(info, stretch=1)

        actions = QHBoxLayout()
        for label, signal in (
            ("Preview", self.preview_requested),
            ("Download", self.download_requested),
            ("Delete", self.delete_requested),
        ):
            btn = QPushButton(label)
            if label == "Delete":
                btn.setObjectName("DangerButton")
            btn.clicked.connect(lambda _=False, s=signal: s.emit(self._report_id))
            actions.addWidget(btn)
        layout.addLayout(actions)

    @property
    def report_id(self) -> UUID:
        return self._report_id

    @property
    def pdf_path(self) -> Path:
        return self._pdf_path
