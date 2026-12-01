"""Thin facade for single-player gameplay using ``GameEngine``."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any
from uuid import UUID

import numpy as np

from src.ai.detection_result import DetectionResult
from src.capture.capture_manager import CaptureManager
from src.core.enums import DifficultyLevel, ExpressionLabel, GameState
from src.game.difficulty import DifficultyConfig
from src.game.game_engine import EngineEvent, EngineSnapshot, GameEngine, GameEngineConfig
from src.game.scoring import ScoringSystem
from src.game.session import GameSession
from src.results.game_result import GameResult
from src.results.result_manager import ResultManager


class SinglePlayerGame:
    """Coordinates engine, capture, and result persistence for one player."""

    def __init__(
        self,
        difficulty: DifficultyConfig,
        *,
        scoring: ScoringSystem | None = None,
        enabled_expressions: Sequence[ExpressionLabel] | None = None,
        engine_config: GameEngineConfig | None = None,
        settings: object | None = None,
        clock: Any = None,
        capture_root: Path | None = None,
        sessions_dir: Path | None = None,
        project_root: Path | None = None,
    ) -> None:
        root = project_root
        if settings is not None and root is None:
            root = getattr(settings, "project_root", None)
        cap_root = capture_root or (
            (root / "storage" / "captures") if root is not None else Path("storage/captures")
        )
        sess_dir = sessions_dir or (
            (root / "storage" / "sessions") if root is not None else Path("storage/sessions")
        )

        self._capture: CaptureManager | None = None
        self._session_id: UUID | None = None
        atomic = True
        if settings is not None:
            atomic = bool(getattr(settings, "enable_atomic_session_writes", True))
        self._result_manager = ResultManager(sess_dir, atomic_writes=atomic)
        self._capture_root = cap_root
        self._settings = settings

        self.engine = GameEngine(
            difficulty,
            scoring=scoring,
            enabled_expressions=enabled_expressions,
            engine_config=engine_config,
            settings=settings,
            clock=clock,
        )

    @property
    def state(self) -> GameState:
        return self.engine.state

    def snapshot(self) -> EngineSnapshot:
        return self.engine.snapshot()

    def drain_events(self) -> list[EngineEvent]:
        return self.engine.drain_events()

    def start_new_game(self) -> None:
        self.engine.start_setup()

    def configure(
        self,
        player_name: str,
        difficulty: DifficultyConfig,
        capture_consent: bool,
    ) -> GameSession:
        session = self.engine.configure_session(player_name, difficulty, capture_consent)
        self._session_id = session.session_id
        self._capture = CaptureManager.from_settings(
            session_id=session.session_id,
            player_id=session.player.player_id,
            capture_root=self._capture_root,
            consent=capture_consent,
            settings=self._settings,
        )
        self.engine._capture = self._capture  # noqa: SLF001 — facade wires optional capture
        return session

    def begin_camera_check(self) -> None:
        self.engine.begin_camera_check()

    def mark_camera_ready(self) -> None:
        self.engine.mark_camera_ready()

    def start_countdown(self) -> None:
        self.engine.start_countdown()

    def start_round(self, *, resume_timer: bool = False) -> None:
        self.engine.start_round(resume_timer=resume_timer)

    def advance_countdown(self, delta_seconds: float) -> None:
        self.engine.advance_countdown(delta_seconds)

    def on_detection(
        self,
        result: DetectionResult,
        now: float | None = None,
        clean_frame: np.ndarray | None = None,
    ) -> None:
        self.engine.on_detection(result, now=now, clean_frame=clean_frame)

    def poll_round(self, now: float | None = None) -> bool:
        return self.engine.poll_round(now=now)

    def watchdog_tick(self, now: float | None = None) -> bool:
        return self.engine.watchdog_tick(now=now)

    def pause(self) -> None:
        self.engine.pause()

    def resume(self) -> None:
        self.engine.resume()

    def advance_after_transition(self, now: float | None = None) -> None:
        self.engine.advance_after_transition(now=now)

    def restart(self) -> None:
        self.engine.restart()

    def return_to_menu(self) -> None:
        self.engine.return_to_menu()

    def finish_and_save(self) -> GameResult | None:
        session = self.engine.snapshot().session
        if session is None:
            return None
        result = self._result_manager.build_game_result(
            session_id=session.session_id,
            player=session.player,
            difficulty=session.difficulty,
            consent=session.consent,
            started_at=session.started_at,
            round_results=self.engine.round_results,
            scoring=self.engine.scoring,
            success_times=self.engine.success_times,
        )
        self._result_manager.save(result)
        self.close_capture()
        return result

    def close_capture(self) -> None:
        """Drain/stop the JPEG writer before dropping the session."""
        if self._capture is None:
            return
        try:
            self._capture.close()
        finally:
            self._capture = None
            self.engine._capture = None  # noqa: SLF001

    @staticmethod
    def difficulty_from_level(
        level: DifficultyLevel, settings: object | None = None
    ) -> DifficultyConfig:
        if settings is not None:
            return DifficultyConfig.from_level(level, settings)  # type: ignore[arg-type]
        from config.settings import Settings

        return DifficultyConfig.from_level(level, Settings.load())
