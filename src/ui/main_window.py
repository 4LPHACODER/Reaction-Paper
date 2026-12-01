"""Application shell with PDF reports, multiplayer competition, and navigation."""

from __future__ import annotations

import contextlib
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import QMainWindow, QMessageBox, QStackedWidget

from config.settings import Settings
from src.audio.audio_manager import AudioManager
from src.multiplayer.multiplayer_manager import MultiplayerManager
from src.reports.report_config import ReportConfig
from src.reports.report_repository import ReportRepository
from src.results.multiplayer_game_result import MultiplayerGameResult
from src.results.multiplayer_result_manager import MultiplayerResultManager
from src.ui.ai_test_screen import AITestScreen
from src.ui.animations.animation_manager import AnimationManager
from src.ui.camera_worker import CameraWorker
from src.ui.credits_screen import CreditsScreen
from src.ui.design_system.theme_manager import ThemeManager
from src.ui.expression_calibration_screen import ExpressionCalibrationScreen
from src.ui.game_screen import GameScreen
from src.ui.home_screen import HomeScreen
from src.ui.how_to_play_screen import HowToPlayScreen
from src.ui.multiplayer_calibration_screen import MultiplayerCalibrationScreen
from src.ui.multiplayer_detection_screen import MultiplayerDetectionScreen
from src.ui.multiplayer_game_screen import MultiplayerGameScreen
from src.ui.multiplayer_history_screen import MultiplayerHistoryScreen
from src.ui.multiplayer_results_screen import MultiplayerResultsScreen
from src.ui.multiplayer_setup_screen import MultiplayerSetupPayload, MultiplayerSetupScreen
from src.ui.multiplayer_winner_screen import MultiplayerWinnerScreen
from src.ui.onboarding_screen import OnboardingScreen
from src.ui.player_setup_screen import PlayerSetupPayload, PlayerSetupScreen
from src.ui.preferences import UIPreferences, merge_preferences_into_settings
from src.ui.report_history_screen import ReportHistoryScreen
from src.ui.report_preview_screen import ReportPreviewScreen
from src.ui.report_worker import ReportWorker
from src.ui.results_screen import ResultsScreen
from src.ui.settings_screen import SettingsScreen
from src.ui.splash_screen import SplashScreen
from src.utils.logger import get_logger
from src.utils.model_loader import ensure_model_exists

logger = get_logger("main_window")

_IDX_HOME = 0
_IDX_SETUP = 1
_IDX_GAME = 2
_IDX_RESULTS = 3
_IDX_AI_TEST = 4
_IDX_REPORT_PREVIEW = 5
_IDX_REPORT_HISTORY = 6
_IDX_MP_SETUP = 7
_IDX_MP_CALIBRATION = 8
_IDX_MP_DETECTION = 9
_IDX_MP_GAME = 10
_IDX_MP_WINNER = 11
_IDX_MP_RESULTS = 12
_IDX_MP_HISTORY = 13
_IDX_SPLASH = 14
_IDX_ONBOARDING = 15
_IDX_HOW_TO_PLAY = 16
_IDX_SETTINGS = 17
_IDX_CREDITS = 18
_IDX_EXPR_CALIBRATION = 19


class MainWindow(QMainWindow):
    """Stacked navigation shell for Reaction Paper."""

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._worker: CameraWorker | None = None
        self._last_payload: PlayerSetupPayload | None = None
        self._sp_session_thresholds: dict | None = None
        self._last_mp_payload: MultiplayerSetupPayload | None = None
        self._multiplayer_manager: MultiplayerManager | None = None
        self._last_mp_result: MultiplayerGameResult | None = None
        self._report_config = ReportConfig.from_settings(settings)
        self._report_worker = ReportWorker(self._report_config, self)
        self._report_worker.start()
        self._mp_result_manager = MultiplayerResultManager(
            settings.multiplayer_session_dir,
            atomic_writes=settings.enable_atomic_session_writes,
        )
        self._session_recovery_prompted = False

        self._ui_prefs = UIPreferences()
        self.settings = settings
        if settings.save_user_preferences:
            self._ui_prefs = UIPreferences.load(settings.preferences_path)
            merged = merge_preferences_into_settings(self.settings, self._ui_prefs)
            if merged is not self.settings:
                self.settings = merged

        self.theme_manager = ThemeManager.from_settings(self.settings)
        self.animation_manager = AnimationManager.from_settings(self.settings, parent=self)
        self.audio_manager = AudioManager.from_settings(self.settings, qt_parent=self)
        self._is_fullscreen = False
        self._presentation_mode = False
        self._shutdown_done = False

        self.setWindowTitle(settings.app_name)
        self.setMinimumSize(settings.window_min_width, settings.window_min_height)
        width = self._ui_prefs.window_width or settings.window_width
        height = self._ui_prefs.window_height or settings.window_height
        self.resize(width, height)
        self.theme_manager.apply_to(self)

        self._stack = QStackedWidget()
        self.setCentralWidget(self._stack)

        self.home_screen = HomeScreen(settings)
        self.home_screen.set_animation_manager(self.animation_manager)
        self.player_setup_screen = PlayerSetupScreen(settings)
        self.game_screen = GameScreen(settings)
        self.results_screen = ResultsScreen(settings)
        self.ai_test_screen = AITestScreen(settings)
        self.report_preview_screen = ReportPreviewScreen(settings)
        self.report_history_screen = ReportHistoryScreen(settings)
        self.mp_setup_screen = MultiplayerSetupScreen(settings)
        self.mp_calibration_screen = MultiplayerCalibrationScreen(settings)
        self.mp_detection_screen = MultiplayerDetectionScreen(settings)
        self.mp_game_screen = MultiplayerGameScreen(settings)
        self.mp_winner_screen = MultiplayerWinnerScreen()
        self.mp_results_screen = MultiplayerResultsScreen(settings)
        self.mp_history_screen = MultiplayerHistoryScreen(settings)
        self.splash_screen = SplashScreen(settings)
        self.onboarding_screen = OnboardingScreen(settings)
        self.how_to_play_screen = HowToPlayScreen(settings)
        self.settings_screen = SettingsScreen(settings)
        self.credits_screen = CreditsScreen(settings)
        self.expression_calibration_screen = ExpressionCalibrationScreen(settings)

        self.game_screen.set_report_worker(self._report_worker)
        self.results_screen.set_report_worker(self._report_worker)
        self.mp_results_screen.set_report_worker(self._report_worker)

        self.game_screen.set_audio_manager(self.audio_manager)
        self.game_screen.set_animation_manager(self.animation_manager)
        self.mp_game_screen.set_audio_manager(self.audio_manager)
        self.mp_game_screen.set_animation_manager(self.animation_manager)
        self.mp_winner_screen.set_settings(self.settings)
        self.mp_winner_screen.set_animation_manager(self.animation_manager)

        for screen in (
            self.home_screen,
            self.player_setup_screen,
            self.game_screen,
            self.results_screen,
            self.ai_test_screen,
            self.report_preview_screen,
            self.report_history_screen,
            self.mp_setup_screen,
            self.mp_calibration_screen,
            self.mp_detection_screen,
            self.mp_game_screen,
            self.mp_winner_screen,
            self.mp_results_screen,
            self.mp_history_screen,
            self.splash_screen,
            self.onboarding_screen,
            self.how_to_play_screen,
            self.settings_screen,
            self.credits_screen,
            self.expression_calibration_screen,
        ):
            self._stack.addWidget(screen)

        self._wire_signals()
        self._setup_keyboard_shortcuts()
        self._start_launch()

    def _wire_signals(self) -> None:
        self.home_screen.single_player_requested.connect(self.show_player_setup)
        self.home_screen.multiplayer_requested.connect(self.show_multiplayer_setup)
        self.home_screen.ai_test_requested.connect(self.show_ai_test)
        self.home_screen.report_history_requested.connect(self.show_report_history)
        self.home_screen.match_history_requested.connect(self.show_multiplayer_history)
        self.home_screen.exit_requested.connect(self.close)
        self.home_screen.how_to_play_requested.connect(self._navigate_how_to_play)
        self.home_screen.settings_requested.connect(self._navigate_settings)
        self.home_screen.credits_requested.connect(self._navigate_credits)

        self.splash_screen.finished.connect(self._on_splash_finished)
        self.onboarding_screen.finished.connect(self._complete_onboarding)
        self.onboarding_screen.skipped.connect(self._complete_onboarding)
        self.how_to_play_screen.back_requested.connect(self._navigate_home_from_shell)
        self.settings_screen.back_requested.connect(self._navigate_home_from_shell)
        self.settings_screen.settings_saved.connect(self._on_settings_saved)
        self.credits_screen.back_requested.connect(self._navigate_home_from_shell)

        self.player_setup_screen.back_requested.connect(self.show_home)
        self.player_setup_screen.start_requested.connect(self._on_player_setup_start)

        self.expression_calibration_screen.back_requested.connect(self.show_player_setup)
        self.expression_calibration_screen.skip_requested.connect(self._start_game_from_setup)
        self.expression_calibration_screen.continue_requested.connect(
            self._on_expression_calibration_done
        )
        self.expression_calibration_screen.camera_start_requested.connect(self._start_camera)

        self.game_screen.camera_start_requested.connect(self._start_camera)
        self.game_screen.game_finished.connect(self._on_game_finished)
        self.game_screen.main_menu_requested.connect(self._leave_game_to_menu)
        self.game_screen.exit_requested.connect(self.close)

        self.results_screen.play_again_requested.connect(self._play_again)
        self.results_screen.main_menu_requested.connect(self.show_home)
        self.results_screen.exit_requested.connect(self.close)
        self.results_screen.preview_report_requested.connect(self._show_report_preview)
        self.results_screen.history_requested.connect(self.show_report_history)
        self.results_screen.regenerate_game_report_requested.connect(self._regenerate_game_report)

        self.report_preview_screen.back_requested.connect(self._report_preview_back)
        self.report_preview_screen.template_change_requested.connect(
            self._on_report_template_changed
        )
        self.report_preview_screen.regenerate_requested.connect(self._regenerate_game_report)
        self.report_preview_screen.delete_requested.connect(self._delete_preview_file)

        self.report_history_screen.back_requested.connect(self._history_back)
        self.report_history_screen.preview_requested.connect(self._show_report_preview)

        self.ai_test_screen.back_requested.connect(self._leave_ai_test)
        self.ai_test_screen.camera_start_requested.connect(self._start_camera)
        self.ai_test_screen.camera_stop_requested.connect(self._stop_camera)

        self.mp_setup_screen.back_requested.connect(self.show_home)
        self.mp_setup_screen.continue_requested.connect(self._start_multiplayer_calibration)
        self.mp_calibration_screen.back_requested.connect(self.show_multiplayer_setup)
        self.mp_calibration_screen.continue_requested.connect(self.show_multiplayer_detection)
        self.mp_calibration_screen.start_match_requested.connect(self._start_multiplayer_match)
        self.mp_calibration_screen.detection_test_requested.connect(self.show_multiplayer_detection)
        self.mp_calibration_screen.camera_start_requested.connect(self._start_camera)
        self.mp_detection_screen.lobby_requested.connect(self.show_multiplayer_setup)
        self.mp_detection_screen.home_requested.connect(self._leave_multiplayer_to_home)

        self.mp_game_screen.camera_start_requested.connect(self._start_camera)
        self.mp_game_screen.match_finished.connect(self._on_mp_match_finished)
        self.mp_game_screen.main_menu_requested.connect(self._leave_multiplayer_to_home)
        self.mp_game_screen.detection_test_requested.connect(self.show_multiplayer_detection)

        self.mp_winner_screen.continue_requested.connect(self.show_multiplayer_results)
        self.mp_winner_screen.main_menu_requested.connect(self.show_home)

        self.mp_results_screen.main_menu_requested.connect(self.show_home)
        self.mp_results_screen.play_again_requested.connect(self.show_multiplayer_setup)

        self.mp_history_screen.back_requested.connect(self.show_home)
        self.mp_history_screen.open_result_requested.connect(self._open_mp_history_result)

        self._report_worker.report_ready.connect(self._on_async_report_ready)
        self._report_worker.report_failed.connect(self._on_async_report_failed)

    def _setup_keyboard_shortcuts(self) -> None:
        """Global shortcuts for accessibility and presentation (see docs/ACCESSIBILITY.md)."""
        if getattr(self.settings, "enable_fullscreen", True):
            QShortcut(QKeySequence(Qt.Key.Key_F11), self, self._toggle_fullscreen)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, self._exit_fullscreen_or_presentation)
        if getattr(self.settings, "enable_presentation_mode", True):
            QShortcut(QKeySequence(Qt.Key.Key_F10), self, self._toggle_presentation_mode)
        if getattr(self.settings, "enable_how_to_play", True):
            QShortcut(QKeySequence(Qt.Key.Key_F1), self, self._shortcut_how_to_play)
            QShortcut(QKeySequence(Qt.Key.Key_H), self, self._shortcut_how_to_play)
        QShortcut(QKeySequence("Ctrl+,"), self, self._shortcut_open_settings)

    def _toggle_fullscreen(self) -> None:
        if not getattr(self.settings, "enable_fullscreen", True):
            return
        if self.isFullScreen():
            self.showNormal()
            self._is_fullscreen = False
            if self._presentation_mode:
                self._presentation_mode = False
        else:
            self.showFullScreen()
            self._is_fullscreen = True

    def _exit_fullscreen_or_presentation(self) -> None:
        if self._presentation_mode:
            self._presentation_mode = False
            self.showNormal()
            self._is_fullscreen = False
            return
        if self.isFullScreen() or self._is_fullscreen:
            self.showNormal()
            self._is_fullscreen = False

    def _toggle_presentation_mode(self) -> None:
        if not getattr(self.settings, "enable_presentation_mode", True):
            return
        if self._presentation_mode:
            self._presentation_mode = False
            self.showNormal()
            self._is_fullscreen = False
            return
        self._presentation_mode = True
        if not self.isFullScreen():
            self.showFullScreen()
        self._is_fullscreen = True

    def _shortcut_how_to_play(self) -> None:
        if not getattr(self.settings, "enable_how_to_play", True):
            return
        if self._stack.currentIndex() != _IDX_HOME:
            return
        self._navigate_how_to_play()

    def _shortcut_open_settings(self) -> None:
        self._navigate_settings()

    def _start_launch(self) -> None:
        self._stack.setCurrentIndex(_IDX_SPLASH)
        QTimer.singleShot(0, self._run_splash_init)

    def _run_splash_init(self) -> None:
        from src.recovery.storage_recovery import ensure_storage_dirs

        ensure_storage_dirs(
            session_dir=self.settings.session_dir,
            multiplayer_session_dir=self.settings.multiplayer_session_dir,
            pdf_temp_dir=self.settings.pdf_temp_dir,
            reports_dir=self.settings.pdf_output_dir,
            logs_dir=self.settings.log_file.parent,
        )
        self.splash_screen.set_progress(5, "Checking face model…")
        try:
            ensure_model_exists(self.settings.face_model_path)
        except Exception:  # noqa: BLE001
            logger.info("Face model not ready at splash; camera flow may prompt download.")
        self.splash_screen.set_progress(40, "Applying theme…")
        self.theme_manager.apply_to(self)
        self.splash_screen.set_progress(70, "Loading audio…")
        self._replace_audio_manager()
        self.splash_screen.set_progress(100, "Ready")
        self.splash_screen.complete()

    def _on_splash_finished(self) -> None:
        if self._should_show_onboarding():
            self.onboarding_screen.reset()
            self._stack.setCurrentIndex(_IDX_ONBOARDING)
            return
        self.show_home()

    def _should_show_onboarding(self) -> bool:
        if not self.settings.enable_onboarding or not self.settings.show_first_launch_tutorial:
            return False
        return not self._ui_prefs.onboarding_complete

    def _complete_onboarding(self) -> None:
        self._ui_prefs.onboarding_complete = True
        if self.settings.save_user_preferences:
            self._ui_prefs.save(self.settings.preferences_path)
        self._play_nav_sfx()
        self.show_home()

    def _navigate_how_to_play(self) -> None:
        self._play_nav_sfx()
        self._stack.setCurrentIndex(_IDX_HOW_TO_PLAY)

    def _navigate_settings(self) -> None:
        self._play_nav_sfx()
        self.settings_screen.reload()
        self._stack.setCurrentIndex(_IDX_SETTINGS)

    def _navigate_credits(self) -> None:
        self._play_nav_sfx()
        self._stack.setCurrentIndex(_IDX_CREDITS)

    def _navigate_home_from_shell(self) -> None:
        self._play_nav_sfx()
        self.show_home()

    def _play_nav_sfx(self) -> None:
        self.audio_manager.play("click")

    def _maybe_offer_session_recovery(self) -> None:
        if self._session_recovery_prompted:
            return
        self._session_recovery_prompted = True
        from src.recovery.session_recovery import abandon_session, list_recoverable_sessions

        recoverable = list_recoverable_sessions(
            self.settings.session_dir,
            self.settings.multiplayer_session_dir,
        )
        if not recoverable:
            return
        lines = "\n".join(
            f"• {item.session_id[:8]}… ({item.game_mode}, {item.status})"
            for item in recoverable[:8]
        )
        extra = ""
        if len(recoverable) > 8:
            extra = f"\n… and {len(recoverable) - 8} more."
        reply = QMessageBox.question(
            self,
            "Incomplete sessions",
            (
                "One or more game sessions did not finish cleanly.\n\n"
                f"{lines}{extra}\n\n"
                "Mark them as abandoned? Scores will not be recorded or altered."
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        atomic = self.settings.enable_atomic_session_writes
        for item in recoverable:
            try:
                abandon_session(item.path, atomic=atomic)
            except (OSError, ValueError) as exc:
                logger.warning("Could not abandon session %s: %s", item.path, exc)

    def _on_settings_saved(self, prefs: object) -> None:
        if not isinstance(prefs, UIPreferences):
            return
        merged = merge_preferences_into_settings(self.settings, prefs)
        if merged is not self.settings:
            self.settings = merged
        if prefs.enable_sound_effects is not None:
            from dataclasses import replace

            self.settings = replace(self.settings, enable_sound=bool(prefs.enable_sound_effects))
        self._ui_prefs = prefs
        if self.settings.save_user_preferences:
            prefs.save(self.settings.preferences_path)
        self.theme_manager.set_theme(self.settings.ui_theme)
        self.theme_manager.set_reduced_motion(bool(self.settings.enable_reduced_motion))
        self.theme_manager.set_high_contrast(bool(self.settings.enable_high_contrast_mode))
        self.theme_manager.apply_to(self)
        self._replace_animation_manager()
        self._replace_audio_manager()
        self.mp_winner_screen.set_settings(self.settings)
        self._report_config = ReportConfig.from_settings(self.settings)
        self._report_worker.update_config(self._report_config)
        self.results_screen.set_report_config(self._report_config)
        self.report_preview_screen.set_report_config(self._report_config)
        self.show_home()

    def show_home(self) -> None:
        self.game_screen.stop_session()
        self.mp_game_screen.stop_session()
        self._leave_multiplayer_pipeline()
        self._detach_worker_from_screens()
        self._stack.setCurrentIndex(_IDX_HOME)
        if self.settings.enable_session_recovery:
            QTimer.singleShot(0, self._maybe_offer_session_recovery)

    def show_multiplayer_setup(self) -> None:
        self.game_screen.stop_session()
        self.mp_game_screen.stop_session()
        self._leave_multiplayer_pipeline()
        self._stack.setCurrentIndex(_IDX_MP_SETUP)

    def show_multiplayer_calibration(self) -> None:
        self._enter_multiplayer_pipeline()
        self._stack.setCurrentIndex(_IDX_MP_CALIBRATION)
        self.mp_calibration_screen.set_camera_worker(self._worker)
        self._forward_worker_to_active_screen()

    def show_multiplayer_detection(self) -> None:
        manager = self.mp_calibration_screen.manager
        if manager is not None:
            self._multiplayer_manager = manager
            self.mp_detection_screen.bind_manager(manager)
        self._enter_multiplayer_pipeline()
        self._stack.setCurrentIndex(_IDX_MP_DETECTION)
        self.mp_detection_screen.set_camera_worker(self._worker)
        self._forward_worker_to_active_screen()

    def show_multiplayer_game(self) -> None:
        self._enter_multiplayer_pipeline()
        self._stack.setCurrentIndex(_IDX_MP_GAME)
        self.mp_game_screen.set_camera_worker(self._worker)
        self._forward_worker_to_active_screen()

    def show_multiplayer_winner(self) -> None:
        self._stack.setCurrentIndex(_IDX_MP_WINNER)

    def show_multiplayer_results(self) -> None:
        self._stack.setCurrentIndex(_IDX_MP_RESULTS)

    def show_multiplayer_history(self) -> None:
        self.mp_history_screen.refresh()
        self._stack.setCurrentIndex(_IDX_MP_HISTORY)

    def _open_mp_history_result(self, result: object) -> None:
        if not isinstance(result, MultiplayerGameResult):
            return
        self._last_mp_result = result
        self.mp_results_screen.set_result(result)
        self.show_multiplayer_results()

    def _start_multiplayer_calibration(self, payload: object) -> None:
        if not isinstance(payload, MultiplayerSetupPayload):
            return
        self._last_mp_payload = payload
        self.mp_calibration_screen.begin_from_payload(payload)
        self.show_multiplayer_calibration()

    def _start_multiplayer_match(self) -> None:
        manager = self.mp_calibration_screen.manager
        payload = self._last_mp_payload
        if manager is None or payload is None:
            return
        self._multiplayer_manager = manager
        self.mp_game_screen.begin_match(manager, payload)
        self.show_multiplayer_game()

    def _on_mp_match_finished(self, result: object) -> None:
        if not isinstance(result, MultiplayerGameResult):
            return
        self._last_mp_result = result
        self.mp_game_screen.stop_session()
        session_path = None
        try:
            session_path = self._mp_result_manager.save(result)
        except OSError as exc:
            logger.warning("Could not save multiplayer session: %s", exc)
        self._index_multiplayer_match(result, session_path)
        if self.settings.enable_multiplayer_pdf_export and getattr(
            self.settings, "multiplayer_pdf_after_game", True
        ):
            self._request_multiplayer_reports(result, session_path)
        self.mp_winner_screen.set_result(result)
        self.mp_results_screen.set_result(result)
        self.show_multiplayer_winner()

    def _index_multiplayer_match(
        self,
        result: MultiplayerGameResult,
        session_path: object | None,
        *,
        report_refs_json: str = "{}",
    ) -> None:
        if not getattr(self.settings, "enable_multiplayer_history", True):
            return
        try:
            from pathlib import Path

            from src.database.match_repository import MatchRecord, MatchRepository

            winners = tuple(
                p.player_name
                for p in result.player_results
                if p.player_id in set(result.winner_ids)
            )
            top = max((p.total_score for p in result.player_results), default=0)
            repo = MatchRepository(
                self.settings.multiplayer_database_path,
                enable_database_integrity_check=self.settings.enable_database_integrity_check,
            )
            repo.upsert(
                MatchRecord(
                    session_id=result.session_id,
                    mode=result.competition_mode.value,
                    difficulty=result.difficulty.value,
                    completed_at=result.completed_at,
                    player_count=len(result.player_results),
                    winner_names=winners,
                    top_score=top,
                    status="completed",
                    session_path=Path(session_path) if session_path else None,
                    report_refs_json=report_refs_json,
                )
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not index multiplayer match: %s", exc)

    def _leave_multiplayer_to_home(self) -> None:
        self._report_worker.set_active_session(None)
        self._stop_camera()
        self.mp_game_screen.stop_session()
        self.show_home()

    def _request_multiplayer_reports(
        self,
        result: MultiplayerGameResult,
        session_path: object | None,
    ) -> None:
        from src.reports.multiplayer_report_config import MultiplayerReportConfig

        config = MultiplayerReportConfig.from_settings(self.settings)
        if self._report_worker.isRunning():
            self._report_worker.set_active_session(result.session_id)
            self._report_worker.enqueue_multiplayer(result, config)
            self._pending_mp_session_path = session_path
            self._pending_mp_index = result
            return
        try:
            from src.reports.multiplayer_report_generator import generate_multiplayer_reports

            paths = generate_multiplayer_reports(result, config)
            self._index_multiplayer_match(
                result, session_path, report_refs_json=paths.report_refs_json()
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Multiplayer PDF generation failed: %s", exc)

    def _finalize_multiplayer_report_index(self, result: MultiplayerGameResult, refs_json: str) -> None:
        session_path = getattr(self, "_pending_mp_session_path", None)
        if getattr(self, "_pending_mp_index", None) is result:
            self._index_multiplayer_match(result, session_path, report_refs_json=refs_json)
            self._pending_mp_session_path = None
            self._pending_mp_index = None

    def _enter_multiplayer_pipeline(self) -> None:
        if self._worker is not None:
            self._worker.set_pipeline_mode("multi")
            if self._multiplayer_manager is not None:
                self._worker.bind_multiplayer_manager(self._multiplayer_manager)
        elif self._multiplayer_manager is None and self.mp_calibration_screen.manager is not None:
            self._multiplayer_manager = self.mp_calibration_screen.manager

    def _leave_multiplayer_pipeline(self) -> None:
        if self._worker is not None:
            self._worker.set_pipeline_mode("single")
            self._worker.bind_multiplayer_manager(None)
        self._multiplayer_manager = None

    def show_player_setup(self) -> None:
        self._play_nav_sfx()
        self._stack.setCurrentIndex(_IDX_SETUP)

    def show_ai_test(self) -> None:
        self.game_screen.stop_session()
        self._stack.setCurrentIndex(_IDX_AI_TEST)
        self.ai_test_screen.set_camera_worker(self._worker)

    def show_report_history(self) -> None:
        self.report_history_screen.refresh()
        self._stack.setCurrentIndex(_IDX_REPORT_HISTORY)

    def show_home_from_game(self) -> None:
        self._stop_camera()
        self.show_home()

    def _leave_game_to_menu(self) -> None:
        self._stop_camera()
        self.show_home()

    def _leave_ai_test(self) -> None:
        self._stop_camera()
        self.show_home()

    def _on_player_setup_start(self, payload: PlayerSetupPayload) -> None:
        self._last_payload = payload
        self._sp_session_thresholds = None
        if self.settings.enable_expression_calibration:
            self.expression_calibration_screen.reset_session()
            self._stack.setCurrentIndex(_IDX_EXPR_CALIBRATION)
            return
        self._start_game(payload)

    def _on_expression_calibration_done(self, payload: object) -> None:
        from src.ui.expression_calibration_screen import ExpressionCalibrationPayload

        if isinstance(payload, ExpressionCalibrationPayload) and payload.session_thresholds:
            self._sp_session_thresholds = payload.session_thresholds
        if (
            isinstance(payload, ExpressionCalibrationPayload)
            and payload.report is not None
            and self._worker is not None
        ):
            self._worker.apply_neutral_baseline(payload.report.neutral_blendshape_baseline)
        if self._last_payload is not None:
            self._start_game(self._last_payload)

    def _start_game_from_setup(self) -> None:
        self._sp_session_thresholds = None
        if self._last_payload is not None:
            self._start_game(self._last_payload)

    def _start_game(self, payload: PlayerSetupPayload) -> None:
        self._stack.setCurrentIndex(_IDX_GAME)
        self.game_screen.set_camera_worker(self._worker)
        self.game_screen.begin_session(payload)

    def _on_game_finished(self, result: object) -> None:
        from src.results.game_result import GameResult

        if not isinstance(result, GameResult):
            return
        self._stop_camera()
        self.results_screen.set_result(result)
        self._stack.setCurrentIndex(_IDX_RESULTS)
        if (
            self.settings.enable_pdf_export
            and self.settings.enable_pdf_generation
            and self.settings.pdf_after_game
        ):
            self._report_worker.enqueue_game(result, self._report_config)

    def _play_again(self) -> None:
        if self._last_payload is None:
            self.show_player_setup()
            return
        self._start_game(self._last_payload)

    def _show_report_preview(self, path: str) -> None:
        self.report_preview_screen.set_report_config(self._report_config)
        self.report_preview_screen.set_pdf_path(path)
        self._stack.setCurrentIndex(_IDX_REPORT_PREVIEW)

    def _report_preview_back(self) -> None:
        if self._stack.widget(_IDX_RESULTS) == self.results_screen:
            self._stack.setCurrentIndex(_IDX_RESULTS)
        elif self._stack.widget(_IDX_MP_RESULTS) == self.mp_results_screen:
            self._stack.setCurrentIndex(_IDX_MP_RESULTS)
        else:
            self.show_report_history()

    def _history_back(self) -> None:
        if self._last_payload is not None:
            self._stack.setCurrentIndex(_IDX_RESULTS)
        else:
            self.show_home()

    def _on_report_template_changed(self, config: object) -> None:
        from src.reports.report_config import ReportConfig

        if isinstance(config, ReportConfig):
            self._apply_report_config(config)

    def _apply_report_config(self, config: ReportConfig) -> None:
        self._report_config = config
        self._report_worker.update_config(config)
        self.results_screen.set_report_config(config)
        self.report_preview_screen.set_report_config(config)

    def _regenerate_game_report(self, config: object) -> None:
        from src.reports.report_config import ReportConfig
        from src.results.game_result import GameResult

        if not isinstance(config, ReportConfig):
            return
        self._apply_report_config(config)
        result = self.results_screen._result  # noqa: SLF001
        if isinstance(result, GameResult) and self.settings.enable_pdf_export:
            self._report_worker.enqueue_game(result, config)

    def _delete_preview_file(self, path: str) -> None:
        pdf = Path(path)
        repo = ReportRepository(self._report_config.reports_dir, self._report_config.metadata_dir)
        for meta in repo.list_all_metadata():
            if meta.get("pdf_path") == str(pdf):
                from uuid import UUID

                repo.delete_report(UUID(meta["report_id"]))
                break
        else:
            from src.utils.path_sandbox import safe_delete_under

            with contextlib.suppress(ValueError):
                safe_delete_under(pdf, self._report_config.reports_dir.resolve())
        self._report_preview_back()

    def _on_async_report_ready(self, report_type: str, metadata: object) -> None:
        if report_type == "game":
            path = getattr(metadata, "pdf_path", None)
            if path:
                self.results_screen.apply_game_report_path(path)
            return
        if report_type == "multiplayer":
            session_id = getattr(metadata, "session_id", None)
            refs = getattr(metadata, "report_refs_json", None)
            if (
                self._last_mp_result is not None
                and session_id == self._last_mp_result.session_id
                and refs
            ):
                self._finalize_multiplayer_report_index(self._last_mp_result, refs)
            self.mp_results_screen.apply_async_report_metadata(metadata)

    def _on_async_report_failed(self, report_type: str, message: str) -> None:
        logger.warning("Report generation failed (%s): %s", report_type, message)
        if report_type == "multiplayer":
            self.mp_results_screen.on_report_failed(message)

    def _detach_worker_from_screens(self) -> None:
        self.game_screen.set_camera_worker(None)
        self.ai_test_screen.set_camera_worker(None)
        self.mp_calibration_screen.set_camera_worker(None)
        self.mp_detection_screen.set_camera_worker(None)
        self.mp_game_screen.set_camera_worker(None)
        self.expression_calibration_screen.set_camera_worker(None)

    def _start_camera(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._forward_worker_to_active_screen()
            return
        try:
            ensure_model_exists(self.settings.face_model_path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(
                self,
                "Model Missing",
                f"{exc}\n\nRun: python scripts/download_models.py",
            )
            return

        self._worker = CameraWorker(self.settings, parent=self)
        if self._sp_session_thresholds is not None:
            self._worker.apply_session_thresholds(self._sp_session_thresholds)
        self._worker.frame_ready.connect(self._on_frame_ready)
        self._worker.multiplayer_result_ready.connect(self._on_multiplayer_result)
        self._worker.status_changed.connect(self._on_worker_status)
        self._worker.error_occurred.connect(self._on_worker_error)
        self._worker.model_status_changed.connect(self._on_model_status)
        multi_indices = (_IDX_MP_CALIBRATION, _IDX_MP_DETECTION, _IDX_MP_GAME)
        if self._stack.currentIndex() in multi_indices:
            self._worker.set_pipeline_mode("multi")
            manager = self.mp_calibration_screen.manager
            if manager is not None:
                self._multiplayer_manager = manager
                self._worker.bind_multiplayer_manager(manager)
        self._worker.start()
        self._forward_worker_to_active_screen()

    def _forward_worker_to_active_screen(self) -> None:
        current = self._stack.currentWidget()
        if current == self.game_screen:
            self.game_screen.set_camera_worker(self._worker)
        elif current == self.ai_test_screen:
            self.ai_test_screen.set_camera_worker(self._worker)
        elif current == self.mp_calibration_screen:
            self.mp_calibration_screen.set_camera_worker(self._worker)
        elif current == self.mp_detection_screen:
            self.mp_detection_screen.set_camera_worker(self._worker)
        elif current == self.mp_game_screen:
            self.mp_game_screen.set_camera_worker(self._worker)
        elif current == self.expression_calibration_screen:
            self.expression_calibration_screen.set_camera_worker(self._worker)

    def _stop_camera(self) -> None:
        if self._worker is None:
            return
        worker = self._worker
        self._detach_worker_from_screens()
        with contextlib.suppress(RuntimeError, TypeError):
            worker.frame_ready.disconnect(self._on_frame_ready)
            worker.multiplayer_result_ready.disconnect(self._on_multiplayer_result)
            worker.status_changed.disconnect(self._on_worker_status)
            worker.error_occurred.disconnect(self._on_worker_error)
            worker.model_status_changed.disconnect(self._on_model_status)
        worker.blockSignals(True)
        worker.stop()
        worker.join(5000)
        worker.deleteLater()
        self._worker = None

    def _replace_audio_manager(self) -> None:
        old = getattr(self, "audio_manager", None)
        if old is not None:
            with contextlib.suppress(Exception):
                old.shutdown()
        self.audio_manager = AudioManager.from_settings(self.settings, qt_parent=self)
        self.game_screen.set_audio_manager(self.audio_manager)
        self.mp_game_screen.set_audio_manager(self.audio_manager)

    def _replace_animation_manager(self) -> None:
        old = getattr(self, "animation_manager", None)
        if old is not None:
            with contextlib.suppress(Exception):
                old.dispose()
        self.animation_manager = AnimationManager.from_settings(self.settings, parent=self)
        self.home_screen.set_animation_manager(self.animation_manager)
        self.game_screen.set_animation_manager(self.animation_manager)
        self.mp_game_screen.set_animation_manager(self.animation_manager)
        self.mp_winner_screen.set_animation_manager(self.animation_manager)

    def shutdown_services(self) -> None:
        """Ordered teardown while Qt is still alive (also used from aboutToQuit)."""
        if self._shutdown_done:
            return
        self._shutdown_done = True
        with contextlib.suppress(Exception):
            self.game_screen.stop_session()
        with contextlib.suppress(Exception):
            self.mp_game_screen.stop_session()
        self._stop_camera()
        with contextlib.suppress(Exception):
            self._report_worker.shutdown()
        with contextlib.suppress(Exception):
            self.game_screen.set_audio_manager(None)
            self.mp_game_screen.set_audio_manager(None)
            self.home_screen.set_animation_manager(None)
            self.game_screen.set_animation_manager(None)
            self.mp_game_screen.set_animation_manager(None)
            self.mp_winner_screen.set_animation_manager(None)
        with contextlib.suppress(Exception):
            self.animation_manager.dispose()
            self.animation_manager = None  # type: ignore[assignment]
        with contextlib.suppress(Exception):
            self.audio_manager.shutdown()
            self.audio_manager = None  # type: ignore[assignment]
        from PySide6.QtCore import QCoreApplication
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is not None:
            # Drain deferred deletes (deleteLater) before interpreter finalize.
            for _ in range(20):
                app.processEvents()
                QCoreApplication.sendPostedEvents(None, 0)

    def _on_frame_ready(self, rgb_frame: object, result: object, clean_bgr: object) -> None:
        screen = self._stack.currentWidget()
        if screen is self.game_screen:
            self.game_screen.on_frame_ready(rgb_frame, result, clean_bgr)
        elif screen is self.ai_test_screen:
            self.ai_test_screen.on_frame_ready(rgb_frame, result, clean_bgr)
        elif screen is self.mp_calibration_screen:
            self.mp_calibration_screen.on_frame_ready(rgb_frame, result, clean_bgr)
        elif screen is self.mp_detection_screen:
            self.mp_detection_screen.on_frame_ready(rgb_frame, result, clean_bgr)
        elif screen is self.mp_game_screen:
            self.mp_game_screen.on_frame_ready(rgb_frame, result, clean_bgr)

    def _on_multiplayer_result(self, result: object) -> None:
        screen = self._stack.currentWidget()
        if screen is self.mp_calibration_screen:
            self.mp_calibration_screen.on_multiplayer_result(result)
        elif screen is self.mp_detection_screen:
            self.mp_detection_screen.on_multiplayer_result(result)
        elif screen is self.mp_game_screen:
            self.mp_game_screen.on_multiplayer_result(result)

    def _on_worker_status(self, status: str) -> None:
        if self._stack.currentWidget() == self.game_screen:
            self.game_screen.on_worker_status(status)
        if self._stack.currentWidget() == self.ai_test_screen:
            self.ai_test_screen.on_worker_status(status)
        if self._stack.currentWidget() == self.mp_game_screen:
            self.mp_game_screen.on_worker_status(status)

    def _on_worker_error(self, message: str) -> None:
        logger.error("Camera worker error: %s", message)
        if self._stack.currentWidget() == self.ai_test_screen:
            self.ai_test_screen.on_worker_error(message)
        else:
            QMessageBox.warning(self, "Camera / AI Error", message)

    def _on_model_status(self, ready: bool, message: str) -> None:
        if self._stack.currentWidget() == self.ai_test_screen:
            self.ai_test_screen.on_model_status(ready, message)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        remember = self._ui_prefs.remember_window_geometry
        if remember is None:
            remember = True
        if self.settings.save_user_preferences and remember:
            self._ui_prefs.window_width = self.width()
            self._ui_prefs.window_height = self.height()
            self._ui_prefs.save(self.settings.preferences_path)
        self.shutdown_services()
        event.accept()
