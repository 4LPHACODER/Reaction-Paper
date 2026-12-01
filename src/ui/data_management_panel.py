"""Destructive local data controls (settings tab)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from uuid import UUID

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.core.resource_manager import resolve_storage_roots
from src.database.database import connect
from src.reports.report_config import ReportConfig
from src.reports.report_repository import ReportRepository
from src.utils.path_sandbox import assert_under_root, safe_delete_under


def _clear_children(directory: Path, root: Path) -> int:
    directory = directory.resolve()
    assert_under_root(directory, root)
    removed = 0
    if not directory.is_dir():
        return removed
    for child in list(directory.iterdir()):
        safe_delete_under(child, root)
        removed += 1
    return removed


class DataManagementPanel(QWidget):
    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._roots = resolve_storage_roots(settings)
        self._managed_root = self._roots.data_root.resolve()

        lay = QVBoxLayout(self)
        note = QLabel(
            "All Reaction Paper data stays on this device. PDFs you export to "
            "Downloads or other folders are outside app control — remove those manually."
        )
        note.setWordWrap(True)
        note.setObjectName("Muted")
        lay.addWidget(note)

        open_btn = QPushButton("Open managed storage folder")
        open_btn.clicked.connect(self._open_storage)
        lay.addWidget(open_btn)

        for label, handler in (
            ("Delete all reaction captures", self._delete_captures),
            ("Delete all managed PDF reports", self._delete_reports),
            ("Delete multiplayer match history", self._delete_match_history),
            ("Reset saved UI preferences", self._delete_preferences),
        ):
            btn = QPushButton(label)
            btn.setObjectName("DangerButton")
            btn.clicked.connect(handler)
            lay.addWidget(btn)

        lay.addStretch(1)

    def _confirm(self, title: str, body: str) -> bool:
        answer = QMessageBox.question(
            self,
            title,
            body,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def _open_storage(self) -> None:
        self._managed_root.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._managed_root)))

    def _delete_captures(self) -> None:
        if not self._confirm(
            "Delete captures",
            "Permanently delete all reaction capture images under managed storage?",
        ):
            return
        seen: set[Path] = set()
        removed = 0
        for candidate in (
            self._settings.capture_dir,
            self._settings.multiplayer_capture_dir,
            self._roots.captures,
        ):
            directory = candidate.resolve()
            if directory in seen:
                continue
            seen.add(directory)
            try:
                removed += _clear_children(directory, self._managed_root)
            except ValueError:
                continue
        QMessageBox.information(
            self,
            "Delete captures",
            f"Removed {removed} capture item(s) from managed storage.",
        )

    def _delete_reports(self) -> None:
        if not self._confirm(
            "Delete reports",
            "Permanently delete managed PDF reports and sidecar metadata?",
        ):
            return
        cfg = ReportConfig.from_settings(self._settings)
        repo = ReportRepository(cfg.reports_dir, cfg.metadata_dir)
        removed = 0
        for meta in list(repo.list_all_metadata()):
            rid = meta.get("report_id")
            if not rid:
                continue
            if repo.delete_report(UUID(str(rid))):
                removed += 1
        for directory in (cfg.reports_dir, cfg.metadata_dir, cfg.temp_dir):
            try:
                removed += _clear_children(directory.resolve(), self._managed_root)
            except ValueError:
                continue
        QMessageBox.information(self, "Delete reports", f"Removed {removed} managed report item(s).")

    def _delete_match_history(self) -> None:
        if not self._confirm(
            "Delete match history",
            "Permanently delete all multiplayer match history rows and session JSON files?",
        ):
            return
        try:
            with connect(self._settings.multiplayer_database_path) as conn:
                conn.execute("DELETE FROM matches")
                conn.commit()
        except sqlite3.Error as exc:
            QMessageBox.warning(self, "Delete match history", f"Database error:\n{exc}")
            return

        removed = 0
        for directory in (
            self._settings.multiplayer_session_dir,
            self._roots.sessions / "multiplayer",
        ):
            directory = directory.resolve()
            if not directory.is_dir():
                continue
            for child in list(directory.iterdir()):
                if child.suffix != ".json":
                    continue
                try:
                    safe_delete_under(child, self._managed_root)
                    removed += 1
                except ValueError:
                    continue
        QMessageBox.information(
            self,
            "Delete match history",
            f"Match history cleared ({removed} session file(s) removed).",
        )

    def _delete_preferences(self) -> None:
        if not self._confirm(
            "Reset preferences",
            "Delete saved UI preference overrides? Environment defaults still apply.",
        ):
            return
        path = self._settings.preferences_path.resolve()
        try:
            safe_delete_under(path, self._managed_root)
        except ValueError:
            path.unlink(missing_ok=True)
        QMessageBox.information(self, "Reset preferences", "UI preferences file removed.")