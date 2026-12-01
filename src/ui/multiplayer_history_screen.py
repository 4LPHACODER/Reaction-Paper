"""List past multiplayer matches (SQLite index with JSON session fallback)."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings


class MultiplayerHistoryScreen(QWidget):
    back_requested = Signal()
    open_result_requested = Signal(object)

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._sessions_dir = settings.multiplayer_session_dir
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        title = QLabel("Match History")
        title.setObjectName("AppTitle")
        root.addWidget(title)

        self._list = QListWidget()
        root.addWidget(self._list, stretch=1)

        row = QHBoxLayout()
        back = QPushButton("← Back")
        back.clicked.connect(self.back_requested.emit)
        row.addWidget(back)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        row.addWidget(refresh)
        open_btn = QPushButton("Open")
        open_btn.clicked.connect(self._open_selected)
        row.addWidget(open_btn)
        delete_btn = QPushButton("Delete")
        delete_btn.setObjectName("DangerButton")
        delete_btn.clicked.connect(self._delete_selected)
        row.addWidget(delete_btn)
        row.addStretch(1)
        root.addLayout(row)

    def refresh(self) -> None:
        self._list.clear()
        if getattr(self.settings, "enable_multiplayer_history", True):
            try:
                from src.database.match_repository import MatchRepository

                repo = MatchRepository(
                    self.settings.multiplayer_database_path,
                    enable_database_integrity_check=self.settings.enable_database_integrity_check,
                )
                for record in repo.list_matches(limit=100):
                    winners = ", ".join(record.winner_names) or "—"
                    label = (
                        f"{record.completed_at.isoformat(timespec='seconds')} · "
                        f"{record.mode} · {record.difficulty} · "
                        f"{record.player_count}p · top {record.top_score} · {winners}"
                    )
                    item = QListWidgetItem(label)
                    item.setData(256, str(record.session_id))
                    item.setData(257, "sqlite")
                    self._list.addItem(item)
                if self._list.count() > 0:
                    return
            except Exception:  # noqa: BLE001
                pass

        paths = sorted(
            self._sessions_dir.glob("session_*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for path in paths:
            item = QListWidgetItem(self._label_for(path))
            item.setData(256, str(path))
            item.setData(257, "json")
            self._list.addItem(item)

    def _label_for(self, path: Path) -> str:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            sid = str(raw.get("session_id", path.stem))
            mode = raw.get("competition_mode", "multiplayer")
            completed = raw.get("completed_at", "")
            return f"{sid[:8]}… · {mode} · {completed}"
        except (OSError, json.JSONDecodeError):
            return path.name

    def _open_selected(self) -> None:
        item = self._list.currentItem()
        if item is None:
            return
        kind = item.data(257)
        try:
            from src.results.multiplayer_result_manager import MultiplayerResultManager

            manager = MultiplayerResultManager(
                self._sessions_dir,
                atomic_writes=self.settings.enable_atomic_session_writes,
            )
            if kind == "sqlite":
                result = manager.load(UUID(str(item.data(256))))
            else:
                path = Path(str(item.data(256)))
                sid = path.stem.replace("session_", "")
                result = manager.load(UUID(sid))
            self.open_result_requested.emit(result)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Open", f"Could not open match:\n{exc}")

    def _delete_selected(self) -> None:
        item = self._list.currentItem()
        if item is None:
            return
        confirm = QMessageBox.question(
            self,
            "Delete Match",
            "Delete match history entry and local session JSON if present?",
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        kind = item.data(257)
        try:
            if kind == "sqlite":
                from src.database.match_repository import MatchRepository

                sid = UUID(str(item.data(256)))
                MatchRepository(
                    self.settings.multiplayer_database_path,
                    enable_database_integrity_check=self.settings.enable_database_integrity_check,
                ).delete(sid)
                path = self._sessions_dir / f"session_{sid}.json"
                if path.is_file():
                    path.unlink()
            else:
                Path(str(item.data(256))).unlink(missing_ok=True)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Delete", f"Could not delete:\n{exc}")
            return
        self.refresh()
