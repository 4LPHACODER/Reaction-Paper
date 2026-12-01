"""Background PDF report generation on a bounded queue (max 2 pending jobs)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from PySide6.QtCore import QMutex, QMutexLocker, QThread, QWaitCondition, Signal

from src.game.game_engine import EngineSnapshot
from src.reports.multiplayer_report_config import MultiplayerReportConfig
from src.reports.report_config import ReportConfig
from src.reports.report_manager import ReportManager
from src.results.game_result import GameResult
from src.results.multiplayer_game_result import MultiplayerGameResult
from src.results.round_result import RoundResult
from src.utils.logger import get_logger

logger = get_logger("report_worker")


@dataclass(frozen=True)
class ReportJobMetadata:
    """Emitted on ``report_ready`` alongside the PDF path."""

    report_kind: str
    session_id: UUID
    round_id: UUID | None
    pdf_path: str
    report_id: str | None = None
    report_refs_json: str | None = None
    summary_hint: str | None = None


@dataclass(frozen=True)
class _RoundJob:
    round_result: RoundResult
    player_name: str
    game_mode: str
    difficulty: str
    started_at: datetime
    capture_consent: bool
    session_id: UUID
    config: ReportConfig


@dataclass(frozen=True)
class _GameJob:
    game_result: GameResult
    config: ReportConfig


@dataclass(frozen=True)
class _MultiplayerJob:
    mp_result: MultiplayerGameResult
    config: MultiplayerReportConfig
    session_id: UUID


class ReportWorker(QThread):
    """Runs ``ReportManager`` off the UI thread with idempotent generation."""

    report_ready = Signal(str, object)
    report_failed = Signal(str, str)
    report_progress = Signal(str)

    _QUEUE_MAX = 2

    def __init__(self, config: ReportConfig, parent: object | None = None) -> None:
        super().__init__(parent)
        self._config = config
        self._manager = ReportManager(config)
        self._queue: deque[_RoundJob | _GameJob | _MultiplayerJob] = deque()
        self._mutex = QMutex()
        self._wait = QWaitCondition()
        self._shutting_down = False
        self._active_session_id: UUID | None = None

    def set_active_session(self, session_id: UUID | None) -> None:
        with QMutexLocker(self._mutex):
            self._active_session_id = session_id

    def update_config(self, config: ReportConfig) -> None:
        with QMutexLocker(self._mutex):
            self._config = config
            self._manager = ReportManager(config)

    def enqueue_round(
        self,
        round_result: RoundResult,
        session_snapshot: EngineSnapshot | GameResult | object,
        config: ReportConfig | None = None,
    ) -> None:
        ctx = _session_context(session_snapshot)
        if ctx is None:
            return
        session_id, player_name, game_mode, difficulty, started_at, consent = ctx
        if self._active_session_id is not None and session_id != self._active_session_id:
            return
        job = _RoundJob(
            round_result=round_result,
            player_name=player_name,
            game_mode=game_mode,
            difficulty=difficulty,
            started_at=started_at,
            capture_consent=consent,
            session_id=session_id,
            config=config or self._config,
        )
        with QMutexLocker(self._mutex):
            if len(self._queue) >= self._QUEUE_MAX:
                self._queue.popleft()
            self._queue.append(job)
            self._wait.wakeOne()

    def enqueue_game(self, game_result: GameResult, config: ReportConfig | None = None) -> None:
        job = _GameJob(game_result=game_result, config=config or self._config)
        with QMutexLocker(self._mutex):
            if len(self._queue) >= self._QUEUE_MAX:
                self._queue.popleft()
            self._queue.append(job)
            self._wait.wakeOne()

    def enqueue_multiplayer(
        self,
        mp_result: MultiplayerGameResult,
        config: MultiplayerReportConfig | None = None,
    ) -> None:
        session_id = mp_result.session_id
        if self._active_session_id is not None and session_id != self._active_session_id:
            return
        if config is None:
            from config.settings import Settings

            resolved = MultiplayerReportConfig.from_settings(Settings.load())
        else:
            resolved = config
        job = _MultiplayerJob(mp_result=mp_result, config=resolved, session_id=session_id)
        with QMutexLocker(self._mutex):
            if len(self._queue) >= self._QUEUE_MAX:
                self._queue.popleft()
            self._queue.append(job)
            self._wait.wakeOne()

    def shutdown(self, *, wait_ms: int = 30_000) -> bool:
        with QMutexLocker(self._mutex):
            self._shutting_down = True
            self._wait.wakeOne()
        stopped = self.wait(wait_ms)
        if not stopped:
            logger.warning("Report worker did not stop within %sms (no terminate)", wait_ms)
        return stopped

    def run(self) -> None:
        while True:
            with QMutexLocker(self._mutex):
                while not self._queue and not self._shutting_down:
                    self._wait.wait(self._mutex)
                if self._shutting_down and not self._queue:
                    return
                job = self._queue.popleft() if self._queue else None
            if job is None:
                continue
            self._run_job(job)

    def _run_job(self, job: _RoundJob | _GameJob | _MultiplayerJob) -> None:
        if isinstance(job, _MultiplayerJob):
            self._run_multiplayer_job(job)
            return
        if isinstance(job, _RoundJob):
            if self._active_session_id is not None and job.session_id != self._active_session_id:
                return
            kind = "round"
            self.report_progress.emit(f"Creating round {job.round_result.round_number} report…")
            try:
                path = self._manager.generate_round(
                    job.round_result,
                    player_name=job.player_name,
                    game_mode=job.game_mode,
                    difficulty=job.difficulty,
                    started_at=job.started_at,
                    capture_consent=job.capture_consent,
                )
                meta = ReportJobMetadata(
                    report_kind=kind,
                    session_id=job.session_id,
                    round_id=job.round_result.round_id,
                    pdf_path=str(path),
                )
                self.report_ready.emit(kind, meta)
            except Exception as exc:  # noqa: BLE001
                self.report_failed.emit(kind, str(exc))
        else:
            kind = "game"
            self.report_progress.emit("Creating game report…")
            try:
                if job.config is not self._config:
                    manager = ReportManager(job.config)
                else:
                    manager = self._manager
                path = manager.generate_game(job.game_result)
                meta = ReportJobMetadata(
                    report_kind=kind,
                    session_id=job.game_result.session_id,
                    round_id=None,
                    pdf_path=str(path),
                )
                self.report_ready.emit(kind, meta)
            except Exception as exc:  # noqa: BLE001
                self.report_failed.emit(kind, str(exc))

    def _run_multiplayer_job(self, job: _MultiplayerJob) -> None:
        if self._active_session_id is not None and job.session_id != self._active_session_id:
            return
        kind = "multiplayer"
        self.report_progress.emit("Creating multiplayer reports…")
        try:
            from src.reports.multiplayer_report_generator import generate_multiplayer_reports

            paths = generate_multiplayer_reports(job.mp_result, job.config)
            parts = [f"Folder: {paths.output_dir}"]
            if paths.group is not None:
                parts.append(f"Group: {paths.group.name}")
            if paths.winner is not None:
                parts.append(f"Winner: {paths.winner.name}")
            if paths.individual:
                parts.append(f"Individual: {len(paths.individual)} file(s)")
            hint = " · ".join(parts)
            primary = str(paths.winner or paths.group or paths.output_dir)
            meta = ReportJobMetadata(
                report_kind=kind,
                session_id=job.session_id,
                round_id=None,
                pdf_path=primary,
                report_refs_json=paths.report_refs_json(),
                summary_hint=hint,
            )
            self.report_ready.emit(kind, meta)
        except Exception as exc:  # noqa: BLE001
            self.report_failed.emit(kind, str(exc))


def _session_context(
    snapshot: object,
) -> tuple[UUID, str, str, str, datetime, bool] | None:
    if isinstance(snapshot, GameResult):
        return (
            snapshot.session_id,
            snapshot.player_name,
            snapshot.game_mode,
            snapshot.difficulty.value,
            snapshot.started_at,
            snapshot.capture_consent,
        )
    if isinstance(snapshot, EngineSnapshot) and snapshot.session is not None:
        session = snapshot.session
        return (
            session.session_id,
            session.player.player_name,
            getattr(session, "game_mode", "single_player"),
            session.difficulty.level.value,
            session.started_at,
            session.consent,
        )
    session = getattr(snapshot, "session", None)
    if session is not None:
        player = getattr(session, "player", None)
        difficulty = getattr(session, "difficulty", None)
        if player is None or difficulty is None:
            return None
        level = getattr(difficulty, "level", difficulty)
        diff_value = level.value if hasattr(level, "value") else str(level)
        return (
            session.session_id,
            player.player_name,
            getattr(session, "game_mode", "single_player"),
            diff_value,
            session.started_at,
            bool(getattr(session, "consent", False)),
        )
    return None
