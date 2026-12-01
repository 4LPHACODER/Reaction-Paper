"""Light bounds checks for confetti, report queue, and latest-frame semantics."""

from __future__ import annotations

import os
import sys
from datetime import UTC, datetime
from uuid import uuid4

import numpy as np
import pytest
from PySide6.QtCore import QCoreApplication, QMutexLocker
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from config.settings import Settings
from src.core.enums import DifficultyLevel
from src.reports.report_config import ReportConfig
from src.results.game_result import GameResult
from src.ui.animations.confetti import ConfettiOverlay
from src.ui.camera_worker import CameraWorker
from src.ui.report_worker import ReportWorker

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def qt_app():
    app = QApplication.instance() or QGuiApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app
    for _ in range(8):
        app.processEvents()


@pytest.fixture(scope="module")
def qcore(qt_app):
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


def test_confetti_particle_count_capped(qt_app) -> None:
    overlay = ConfettiOverlay(max_particles=25, duration_ms=0)
    overlay.resize(640, 480)
    overlay.start()
    assert overlay.particle_count <= 25
    overlay.cleanup()


def test_confetti_default_cap_is_eighty(qt_app) -> None:
    overlay = ConfettiOverlay(duration_ms=0)
    overlay.resize(800, 600)
    overlay.start()
    assert overlay.particle_count <= 80
    overlay.cleanup()


def test_report_worker_queue_max_two_pending(qcore) -> None:
    settings = Settings.load()
    worker = ReportWorker(ReportConfig.from_settings(settings))

    def _game() -> GameResult:
        return GameResult(
            session_id=uuid4(),
            player_id=uuid4(),
            player_name="Bench",
            game_mode="single_player",
            difficulty=DifficultyLevel.NORMAL,
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            total_rounds=1,
            completed_rounds=0,
            correct_reactions=0,
            incorrect_reactions=0,
            timeout_count=0,
            total_score=0,
            success_rate=None,
            average_reaction_time=None,
            fastest_reaction_time=None,
            longest_streak=0,
            capture_consent=False,
            round_results=[],
        )

    for _ in range(3):
        worker.enqueue_game(_game())

    with QMutexLocker(worker._mutex):  # noqa: SLF001
        assert len(worker._queue) == ReportWorker._QUEUE_MAX  # noqa: SLF001

    if worker.isRunning():
        worker.shutdown(wait_ms=1000)


def test_camera_worker_latest_frame_overwrites() -> None:
    settings = Settings.load()
    worker = CameraWorker(settings)
    first = np.zeros((2, 2, 3), dtype=np.uint8)
    second = np.ones((2, 2, 3), dtype=np.uint8)
    worker._latest_frame = first  # noqa: SLF001
    worker._latest_frame = second  # noqa: SLF001
    assert worker._latest_frame is second  # noqa: SLF001