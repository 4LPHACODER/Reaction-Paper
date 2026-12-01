"""Multiplayer async report worker enqueue behavior."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest
from PySide6.QtCore import QCoreApplication, QMutexLocker

from src.reports.multiplayer_report_config import MultiplayerReportConfig
from src.results.multiplayer_game_result import MultiplayerGameResult
from src.ui.report_worker import ReportWorker

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def qcore():
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


def _minimal_mp_result() -> MultiplayerGameResult:
    from datetime import UTC, datetime

    from src.core.enums import DifficultyLevel
    from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode

    return MultiplayerGameResult(
        session_id=uuid4(),
        competition_mode=MultiplayerCompetitionMode.RACE,
        difficulty=DifficultyLevel.EASY,
        total_rounds=1,
        completed_rounds=0,
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        player_results=[],
        round_results=[],
        winner_ids=[],
    )


def test_enqueue_multiplayer_rejects_stale_session(qcore, tmp_path) -> None:
    from config.settings import Settings
    from src.reports.report_config import ReportConfig

    settings = Settings.load()
    worker = ReportWorker(ReportConfig.from_settings(settings))
    active = uuid4()
    worker.set_active_session(active)
    result = _minimal_mp_result()
    mp_config = MultiplayerReportConfig.from_settings(settings)
    worker.enqueue_multiplayer(result, mp_config)
    with QMutexLocker(worker._mutex):  # noqa: SLF001
        assert len(worker._queue) == 0

    worker.set_active_session(result.session_id)
    worker.enqueue_multiplayer(result, mp_config)
    with QMutexLocker(worker._mutex):  # noqa: SLF001
        assert len(worker._queue) == 1
    if worker.isRunning():
        worker.shutdown(wait_ms=1000)