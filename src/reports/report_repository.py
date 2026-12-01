"""Atomic persistence for generated PDFs and metadata JSON."""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from src.reports.report_data import SCHEMA_VERSION, ReportData
from src.utils.path_sandbox import assert_under_root, safe_delete_under


def _atomic_write_bytes(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, suffix=".part")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, dest)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def _atomic_write_text(dest: Path, text: str) -> None:
    _atomic_write_bytes(dest, text.encode("utf-8"))


def _serialize_report_data(data: ReportData) -> dict[str, Any]:
    def dt(v: datetime | None) -> str | None:
        return v.isoformat() if v is not None else None

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "report_id": str(data.report_id),
        "report_kind": data.report_kind,
        "session_id": str(data.session_id),
        "player_id": str(data.player_id),
        "player_name": data.player_name,
        "game_mode": data.game_mode,
        "difficulty": data.difficulty,
        "started_at": dt(data.started_at),
        "completed_at": dt(data.completed_at),
        "capture_consent": data.capture_consent,
        "focus_round_number": data.focus_round_number,
        "summary": asdict(data.summary),
        "rounds": [
            {
                **asdict(r),
                "round_id": str(r.round_id),
                "image_path": str(r.image_path) if r.image_path else None,
                "completed_at": dt(r.completed_at),
            }
            for r in data.rounds
        ],
    }
    return payload


class ReportRepository:
    def __init__(self, reports_root: Path, metadata_root: Path) -> None:
        self.reports_root = reports_root
        self.metadata_root = metadata_root

    def _reports_root_resolved(self) -> Path:
        return self.reports_root.resolve()

    def _metadata_root_resolved(self) -> Path:
        return self.metadata_root.resolve()

    def save_pdf(self, pdf_path: Path, data: ReportData, *, kind: str) -> Path:
        if not pdf_path.is_file():
            raise FileNotFoundError(pdf_path)
        if kind == "round":
            managed = self.reports_root / "rounds" / f"session_{data.session_id}" / pdf_path.name
        else:
            managed = self.reports_root / "games" / f"session_{data.session_id}" / pdf_path.name
        _atomic_write_bytes(managed, pdf_path.read_bytes())
        meta_path = self.metadata_root / f"report_{data.report_id}.json"
        meta = {
            "schema_version": SCHEMA_VERSION,
            "report_id": str(data.report_id),
            "session_id": str(data.session_id),
            "report_kind": kind,
            "pdf_path": str(managed),
            "saved_at": datetime.now().isoformat(),
            "snapshot": _serialize_report_data(data),
        }
        _atomic_write_text(meta_path, json.dumps(meta, indent=2))
        return managed

    def list_session_reports(self, session_id: UUID) -> list[Path]:
        paths: list[Path] = []
        for sub in ("rounds", "games"):
            folder = self.reports_root / sub / f"session_{session_id}"
            if folder.is_dir():
                paths.extend(sorted(folder.glob("*.pdf")))
        return paths

    def list_all_metadata(self) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        if not self.metadata_root.is_dir():
            return records
        for meta in self.metadata_root.glob("report_*.json"):
            try:
                raw = json.loads(meta.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            records.append(raw)
        records.sort(key=lambda item: item.get("saved_at", ""), reverse=True)
        return records

    def load_metadata(self, report_id: UUID) -> dict[str, Any] | None:
        path = self.metadata_root / f"report_{report_id}.json"
        if not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None

    def delete_report(self, report_id: UUID) -> bool:
        meta_path = self.metadata_root / f"report_{report_id}.json"
        if not meta_path.is_file():
            return False
        pdf_path: Path | None = None
        raw: dict[str, Any] = {}
        try:
            raw = json.loads(meta_path.read_text(encoding="utf-8"))
            pdf_raw = raw.get("pdf_path")
            if pdf_raw:
                pdf_path = Path(pdf_raw)
        except (json.JSONDecodeError, OSError):
            pass
        reports_root = self._reports_root_resolved()
        deleted_pdf = False
        if pdf_path is not None:
            try:
                pdf_safe = assert_under_root(pdf_path, reports_root)
            except ValueError:
                pdf_safe = None
            if pdf_safe is not None and pdf_safe.is_file():
                safe_delete_under(pdf_safe, reports_root)
                deleted_pdf = True
                parent = pdf_safe.parent
                if parent.is_dir() and not any(parent.iterdir()):
                    with contextlib.suppress(ValueError):
                        safe_delete_under(parent, reports_root)
        if not deleted_pdf:
            session_id = raw.get("session_id")
            kind = raw.get("report_kind", "game")
            if session_id:
                sub = "rounds" if kind == "round" else "games"
                folder = self.reports_root / sub / f"session_{session_id}"
                if folder.is_dir():
                    for pdf in folder.glob("*.pdf"):
                        try:
                            safe_delete_under(pdf, reports_root)
                        except ValueError:
                            continue
        safe_delete_under(meta_path, self._metadata_root_resolved())
        return True

    def delete_session_reports(self, session_id: UUID) -> int:
        removed = 0
        for sub in ("rounds", "games"):
            folder = self.reports_root / sub / f"session_{session_id}"
            if not folder.is_dir():
                continue
            reports_root = self._reports_root_resolved()
            for pdf in folder.glob("*.pdf"):
                try:
                    safe_delete_under(pdf, reports_root)
                    removed += 1
                except ValueError:
                    continue
            if not any(folder.iterdir()):
                with contextlib.suppress(ValueError):
                    safe_delete_under(folder, reports_root)
        metadata_root = self._metadata_root_resolved()
        for meta in self.metadata_root.glob("report_*.json"):
            try:
                raw = json.loads(meta.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if raw.get("session_id") == str(session_id):
                try:
                    safe_delete_under(meta, metadata_root)
                    removed += 1
                except ValueError:
                    continue
        return removed
