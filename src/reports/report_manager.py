"""Idempotent report generation, retention, and session lifecycle."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Lock
from uuid import UUID

from src.reports.pdf_generator import generate_game_report, generate_round_report
from src.reports.report_builder import from_game_result, from_round_result
from src.reports.report_config import ReportConfig
from src.reports.report_repository import ReportRepository
from src.results.game_result import GameResult
from src.results.round_result import RoundResult
from src.utils.path_sandbox import assert_under_root, safe_delete_under


class ReportManager:
    def __init__(self, config: ReportConfig) -> None:
        self.config = config
        self.repository = ReportRepository(config.reports_dir, config.metadata_dir)
        self._generated: dict[str, Path] = {}
        self._busy: set[str] = set()
        self._lock = Lock()

    def _key_round(self, session_id: UUID, round_id: UUID) -> str:
        return f"{session_id}|round|{round_id}"

    def _key_game(self, session_id: UUID) -> str:
        return f"{session_id}|game"

    def generate_round(
        self,
        rr: RoundResult,
        *,
        player_name: str,
        game_mode: str,
        difficulty: str,
        started_at: datetime,
        capture_consent: bool,
    ) -> Path:
        key = self._key_round(rr.session_id, rr.round_id)
        with self._lock:
            if key in self._generated and self._generated[key].is_file():
                return self._generated[key]
            if key in self._busy:
                raise RuntimeError(f"Report generation in flight: {key}")
            self._busy.add(key)
        try:
            data = from_round_result(
                rr,
                config=self.config,
                player_name=player_name,
                game_mode=game_mode,
                difficulty=difficulty,
                started_at=started_at,
                capture_consent=capture_consent,
            )
            tmp = self.config.temp_dir / f"round_{rr.round_id}.pdf"
            tmp.parent.mkdir(parents=True, exist_ok=True)
            pdf = generate_round_report(data, self.config, output_path=tmp)
            managed = self.repository.save_pdf(pdf, data, kind="round")
            if self.config.delete_temp_reports and tmp.exists() and tmp != managed:
                safe_delete_under(tmp, self.config.temp_dir.resolve())
            with self._lock:
                self._generated[key] = managed
            return managed
        finally:
            with self._lock:
                self._busy.discard(key)

    def generate_game(self, game: GameResult) -> Path:
        key = self._key_game(game.session_id)
        with self._lock:
            if key in self._generated and self._generated[key].is_file():
                return self._generated[key]
            if key in self._busy:
                raise RuntimeError(f"Report generation in flight: {key}")
            self._busy.add(key)
        try:
            data = from_game_result(game, config=self.config)
            tmp = self.config.temp_dir / f"game_{game.session_id}.pdf"
            tmp.parent.mkdir(parents=True, exist_ok=True)
            pdf = generate_game_report(data, self.config, output_path=tmp)
            managed = self.repository.save_pdf(pdf, data, kind="game")
            if self.config.delete_temp_reports and tmp.exists() and tmp != managed:
                safe_delete_under(tmp, self.config.temp_dir.resolve())
            with self._lock:
                self._generated[key] = managed
            return managed
        finally:
            with self._lock:
                self._busy.discard(key)

    def delete_session_reports(self, session_id: UUID) -> int:
        with self._lock:
            to_drop = [k for k in self._generated if k.startswith(f"{session_id}|")]
            for k in to_drop:
                del self._generated[k]
        return self.repository.delete_session_reports(session_id)

    def cleanup_expired(self) -> int:
        """Remove PDFs older than retention within managed report roots only."""
        if self.config.report_retention_days <= 0:
            return 0
        cutoff = datetime.now(UTC) - timedelta(days=self.config.report_retention_days)
        removed = 0
        reports_root = self.config.reports_dir.resolve()
        managed_roots = (
            reports_root / "rounds",
            reports_root / "games",
        )
        for root in managed_roots:
            if not root.is_dir():
                continue
            root = root.resolve()
            for pdf in root.rglob("*.pdf"):
                try:
                    pdf_r = assert_under_root(pdf, reports_root)
                except (OSError, ValueError):
                    continue
                mtime = datetime.fromtimestamp(pdf_r.stat().st_mtime, tz=UTC)
                if mtime < cutoff:
                    try:
                        safe_delete_under(pdf_r, reports_root)
                    except ValueError:
                        continue
                    removed += 1
        return removed

    def is_busy(self, key: str) -> bool:
        with self._lock:
            return key in self._busy
