"""Single-player gameplay screen."""

from __future__ import annotations

import contextlib
import time

import numpy as np
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.ai.detection_result import DetectionResult
from src.audio.audio_manager import AudioManager
from src.core.enums import DifficultyLevel, GameState
from src.game.difficulty import DifficultyConfig
from src.game.rhythm_mode import apply_rhythm_to_difficulty
from src.game.single_player import SinglePlayerGame
from src.reports.report_config import ReportConfig
from src.ui.animations.animation_manager import AnimationManager
from src.ui.animations.confetti import ConfettiOverlay
from src.ui.animations.feedback_effects import CameraBorderFlash
from src.ui.camera_worker import CameraWorker
from src.ui.components.challenge_card import ChallengeCard
from src.ui.components.countdown_widget import CountdownWidget
from src.ui.components.music_bar import MusicBar
from src.ui.components.progress_widget import ProgressWidget
from src.ui.components.reaction_feedback import ReactionFeedback
from src.ui.components.score_widget import ScoreWidget
from src.ui.components.webcam_preview_label import WebcamPreviewLabel
from src.ui.player_setup_screen import PlayerSetupPayload
from src.ui.report_worker import ReportWorker


class GameScreen(QWidget):
    game_finished = Signal(object)
    main_menu_requested = Signal()
    exit_requested = Signal()
    camera_start_requested = Signal()

    TICK_MS = 33

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._worker: CameraWorker | None = None
        self._game: SinglePlayerGame | None = None
        self._difficulty: DifficultyConfig | None = None
        self._last_tick = time.monotonic()
        self._camera_ready = False
        self._report_worker: ReportWorker | None = None
        self._report_config = ReportConfig.from_settings(settings)
        self._audio_manager: AudioManager | None = None
        self._animation_manager: AnimationManager | None = None
        self._last_played_state: GameState | None = None
        self._game_end_celebrated = False
        # Avoid re-show/re-polish every tick while SUCCESS/FAILED (PySide6 none_dealloc risk).
        self._overlay_state_key: tuple[str, str] | None = None
        self._preview_scaled_size: tuple[int, int] | None = None
        self._preview_frame: QFrame | None = None
        self._border_flash: CameraBorderFlash | None = None

        self._tick = QTimer(self)
        self._tick.setInterval(self.TICK_MS)
        self._tick.timeout.connect(self._on_tick)

        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 10, 14, 10)
        outer.setSpacing(10)

        # Compact header: brand, player, difficulty badge, round, music, pause
        header = QHBoxLayout()
        header.setSpacing(10)
        brand = QLabel(getattr(self.settings, "app_name", "Reaction Paper"))
        brand.setObjectName("GameBrand")
        header.addWidget(brand)
        self.player_label = QLabel("Player")
        self.player_label.setObjectName("SectionTitle")
        header.addWidget(self.player_label)
        self.difficulty_label = QLabel("—")
        self.difficulty_label.setObjectName("DifficultyBadge")
        header.addWidget(self.difficulty_label)
        header.addStretch(1)
        self.round_header = QLabel("Round —")
        self.round_header.setObjectName("SectionTitle")
        header.addWidget(self.round_header)
        self.music_status_label = QLabel("Music off")
        self.music_status_label.setObjectName("Muted")
        header.addWidget(self.music_status_label)
        pause_btn = QPushButton("Pause")
        pause_btn.setObjectName("SecondaryButton")
        pause_btn.clicked.connect(self._on_pause)
        header.addWidget(pause_btn)
        outer.addLayout(header)

        # Wide challenge strip: expression art + title + instruction + big timer
        challenge_row = QFrame()
        challenge_row.setObjectName("ChallengeStripRow")
        challenge_lay = QHBoxLayout(challenge_row)
        challenge_lay.setContentsMargins(0, 0, 0, 0)
        challenge_lay.setSpacing(12)
        self.challenge_card = ChallengeCard(strip=True)
        challenge_lay.addWidget(self.challenge_card, stretch=3)
        timer_col = QVBoxLayout()
        timer_col.setSpacing(4)
        self.progress_widget = ProgressWidget()
        timer_col.addWidget(self.progress_widget)
        self.countdown_widget = CountdownWidget()
        timer_col.addWidget(self.countdown_widget)
        challenge_lay.addLayout(timer_col, stretch=1)
        outer.addWidget(challenge_row)

        # Main: camera ~75% + compact score column ~25%
        body = QHBoxLayout()
        body.setSpacing(12)

        preview_card = QFrame()
        preview_card.setObjectName("GamePreviewFrame")
        self._preview_frame = preview_card
        pv_layout = QVBoxLayout(preview_card)
        pv_layout.setContentsMargins(4, 4, 4, 4)
        self.preview_label = WebcamPreviewLabel("Starting camera…")
        self.preview_label.setMinimumSize(640, 420)
        self.preview_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        pv_layout.addWidget(self.preview_label, stretch=1)
        body.addWidget(preview_card, stretch=3)

        score_col = QFrame()
        score_col.setObjectName("GameScoreColumn")
        score_col.setMinimumWidth(160)
        score_col.setMaximumWidth(220)
        score_lay = QVBoxLayout(score_col)
        score_lay.setContentsMargins(0, 0, 0, 0)
        score_lay.setSpacing(8)
        self.score_widget = ScoreWidget()
        score_lay.addWidget(self.score_widget)
        self.reaction_feedback = ReactionFeedback()
        score_lay.addWidget(self.reaction_feedback)
        score_lay.addStretch(1)
        body.addWidget(score_col, stretch=1)
        outer.addLayout(body, stretch=1)

        self.music_bar = MusicBar()
        outer.addWidget(self.music_bar)

        self._border_flash = CameraBorderFlash(
            preview_card,
            reduced_motion=bool(getattr(self.settings, "enable_reduced_motion", False)),
            enable_effects=True,
            duration_ms=380,
        )

        self._overlay_host = QWidget(self)
        self._overlay_host.setObjectName("GameOverlayHost")
        self._overlay_host.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._overlay_host.setStyleSheet("background-color: transparent;")
        self._overlay_host.hide()
        overlay_layout = QStackedLayout(self._overlay_host)
        overlay_layout.setStackingMode(QStackedLayout.StackingMode.StackAll)
        self._round_overlay = QLabel("")
        self._round_overlay.setObjectName("RoundOverlay")
        self._round_overlay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._round_overlay.hide()
        overlay_layout.addWidget(self._round_overlay)

        self._pause_panel = QFrame(self._overlay_host)
        self._pause_panel.setObjectName("PausePanel")
        pause_layout = QVBoxLayout(self._pause_panel)
        pause_title = QLabel("Paused")
        pause_title.setObjectName("AppTitle")
        pause_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pause_layout.addWidget(pause_title)
        for text, slot in (
            ("Resume", self._on_resume),
            ("Restart", self._on_restart),
            ("Main Menu", self._on_main_menu),
            ("Exit", self.exit_requested.emit),
        ):
            btn = QPushButton(text)
            if text == "Resume":
                btn.setObjectName("PrimaryButton")
            pause_layout.addWidget(btn)
            btn.clicked.connect(slot)
        self._pause_panel.hide()
        overlay_layout.addWidget(self._pause_panel)
        self._sync_overlay_host_visibility()

        self._confetti = ConfettiOverlay(
            self,
            reduced_motion=bool(getattr(self.settings, "enable_reduced_motion", False)),
        )
        self._confetti.hide()

    def resizeEvent(self, event) -> None:  # noqa: ANN001, N802
        super().resizeEvent(event)
        if hasattr(self, "_overlay_host"):
            self._overlay_host.setGeometry(self.rect())
            self._overlay_host.raise_()
        if hasattr(self, "_confetti"):
            self._confetti.setGeometry(self.rect())
            self._confetti.raise_()

    def set_audio_manager(self, manager: AudioManager | None) -> None:
        self._audio_manager = manager

    def set_animation_manager(self, manager: AnimationManager | None) -> None:
        self._animation_manager = manager
        self.score_widget.set_animation_manager(manager, self.settings)
        self.countdown_widget.set_animation_manager(manager)

    def _sync_overlay_host_visibility(self) -> None:
        """Keep the host visible only while an overlay child needs painting."""
        # Use isHidden() — isVisible() is false while the host itself is hidden.
        need = (not self._round_overlay.isHidden()) or (not self._pause_panel.isHidden())
        self._overlay_host.setVisible(need)
        self._overlay_host.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            self._pause_panel.isHidden(),
        )
        if need:
            self._overlay_host.raise_()

    def set_report_worker(self, worker: ReportWorker | None) -> None:
        self._report_worker = worker

    def set_camera_worker(self, worker: CameraWorker | None) -> None:
        self._worker = worker
        if worker is not None and self._game is not None and self._difficulty is not None:
            self._worker.set_validation_params(
                self._difficulty.match_threshold,
                self._difficulty.expression_hold_ms,
            )
            self._sync_worker_from_snapshot()

    def begin_session(self, payload: PlayerSetupPayload) -> None:
        self._difficulty = apply_rhythm_to_difficulty(self.settings, payload.difficulty)
        self._camera_ready = False
        self._game = SinglePlayerGame(
            self._difficulty,
            settings=self.settings,
            project_root=self.settings.project_root,
            enabled_expressions=self.settings.enabled_expressions,
        )
        self._game.start_new_game()
        self._game.configure(
            payload.player_name,
            self._difficulty,
            payload.capture_consent,
        )
        self._game.begin_camera_check()

        self.player_label.setText(payload.player_name)
        self.difficulty_label.setText(payload.difficulty.level.value.title())
        self.reaction_feedback.set_compact(
            payload.difficulty.level == DifficultyLevel.HARD
        )
        self.progress_widget.set_duration(self._difficulty.round_duration_seconds)
        self.progress_widget.set_round(0, self._difficulty.total_rounds)
        self.countdown_widget.set_round_duration(self._difficulty.round_duration_seconds)
        self._last_played_state = None
        self._game_end_celebrated = False
        self._overlay_state_key = None

        # Apply hold/threshold once per session (not every tick).
        if self._worker is not None:
            self._worker.set_validation_params(
                self._difficulty.match_threshold,
                self._difficulty.expression_hold_ms,
            )

        self._pause_panel.hide()
        self._round_overlay.hide()
        self._last_tick = time.monotonic()
        self._tick.start()
        self.camera_start_requested.emit()
        self._maybe_start_session_music()
        if self._report_worker is not None and self._game is not None:
            snap = self._game.snapshot()
            if snap.session is not None:
                self._report_worker.set_active_session(snap.session.session_id)

    def on_worker_status(self, status: str) -> None:
        if self._game is None:
            return
        if status == "running" and not self._camera_ready:
            self._camera_ready = True
            self._game.mark_camera_ready()
            if bool(getattr(self.settings, "enable_pre_round_countdown", True)):
                self._game.start_countdown()
            else:
                self._game.start_round()

    def on_frame_ready(
        self,
        rgb_frame: object,
        result: object,
        clean_bgr: object | None = None,
    ) -> None:
        if self._game is None:
            return
        if not isinstance(result, DetectionResult):
            return
        clean = clean_bgr if isinstance(clean_bgr, np.ndarray) else None
        self._game.on_detection(result, now=time.monotonic(), clean_frame=clean)
        self._update_preview(rgb_frame)
        snap = self._game.snapshot()
        self.reaction_feedback.update_from_detection(
            snap.last_detection,
            validation_armed=snap.validation_armed,
            incorrect_feedback=snap.incorrect_feedback,
        )

    def _update_preview(self, rgb_frame: object) -> None:
        if not isinstance(rgb_frame, np.ndarray):
            return
        height, width, channels = rgb_frame.shape
        if channels != 3:
            return
        bytes_per_line = channels * width
        image = QImage(
            rgb_frame.data,
            width,
            height,
            bytes_per_line,
            QImage.Format.Format_RGB888,
        ).copy()
        pixmap = QPixmap.fromImage(image)
        target = self.preview_label.size()
        # Fast path: skip SmoothTransformation every frame when label size is stable.
        size_key = (target.width(), target.height())
        transform = (
            Qt.TransformationMode.SmoothTransformation
            if self._preview_scaled_size != size_key
            else Qt.TransformationMode.FastTransformation
        )
        self._preview_scaled_size = size_key
        self.preview_label.setPixmap(
            pixmap.scaled(
                target,
                Qt.AspectRatioMode.KeepAspectRatio,
                transform,
            )
        )

    def _on_tick(self) -> None:
        if self._game is None:
            return
        now = time.monotonic()
        delta = now - self._last_tick
        self._last_tick = now
        snap = self._game.snapshot()

        if snap.state == GameState.COUNTDOWN and snap.countdown_remaining is not None:
            self._game.advance_countdown(delta)
            snap = self._game.snapshot()

        if snap.state == GameState.ROUND_ACTIVE:
            self._game.poll_round(now=now)
            # Watchdog: recover if remaining hit 0 but finalization was missed.
            if (
                self._game.state == GameState.ROUND_ACTIVE
                and bool(getattr(self.settings, "enable_gameplay_watchdog", True))
            ):
                self._game.watchdog_tick(now=now)
            snap = self._game.snapshot()

        if snap.state in {
            GameState.ROUND_SUCCESS,
            GameState.ROUND_FAILED,
            GameState.ROUND_TRANSITION,
        }:
            self._game.advance_after_transition(now=now)
            snap = self._game.snapshot()

        if snap.state == GameState.GAME_OVER:
            self._tick.stop()
            self._maybe_stop_session_music()
            self._celebrate_game_end()
            result = self._game.finish_and_save()
            if result is not None:
                self.game_finished.emit(result)
            return

        self._drain_round_report_events()

        self._sync_worker_from_snapshot(snap)
        self._refresh_ui(snap)

    def _sync_worker_from_snapshot(self, snap=None) -> None:
        if self._worker is None or self._difficulty is None:
            return
        if snap is None and self._game is not None:
            snap = self._game.snapshot()
        if snap is None:
            return
        active = snap.state == GameState.ROUND_ACTIVE
        self._worker.set_validation_enabled(active and snap.validation_armed)
        self._worker.set_target_expression(snap.target_expression)
        token = str(snap.round_id) if snap.round_id and active else None
        self._worker.set_round_token(token)
        self._worker.set_show_debug(bool(getattr(self.settings, "show_debug_panel", False)))
        self._worker.set_draw_landmarks(self.settings.enable_face_landmarks)

    def _refresh_ui(self, snap) -> None:
        player = snap.player
        match_score = None
        status_text = snap.state.value.replace("_", " ").title()
        if snap.last_detection is not None:
            match_score = snap.last_detection.match_score
            status_text = snap.last_detection.validation_status.value.replace("_", " ").title()
        if player is not None:
            self.score_widget.update_from_player(
                total_score=player.total_score,
                current_streak=player.current_streak,
                correct=player.correct_reactions,
                match_score=match_score,
                status_text=status_text,
            )
        self.progress_widget.set_round(snap.round_number, snap.total_rounds)
        self.progress_widget.set_remaining(snap.remaining_seconds)
        self.round_header.setText(f"Round {snap.round_number}/{snap.total_rounds}")
        self._refresh_music_bar(snap)

        if snap.state == GameState.COUNTDOWN:
            self.countdown_widget.set_value(snap.countdown_remaining)
            self.challenge_card.set_expression(snap.target_expression)
            self._hide_round_overlay()
            self._pause_panel.hide()
        elif snap.state == GameState.ROUND_ACTIVE:
            self.countdown_widget.hide()
            self.challenge_card.set_expression(snap.target_expression)
            self._hide_round_overlay()
            self._pause_panel.hide()
        elif snap.state == GameState.ROUND_SUCCESS:
            self._show_round_overlay("Success!", snap)
        elif snap.state == GameState.ROUND_FAILED:
            self._show_round_overlay("Failed", snap)
        elif snap.state == GameState.ROUND_TRANSITION:
            fast_rounds = not bool(
                getattr(self.settings, "enable_countdown_every_round", False)
            )
            if fast_rounds:
                # Hard/normal default: keep webcam visible between rounds.
                self._hide_round_overlay()
            else:
                text = self._round_overlay.text() if self._round_overlay.text() else "…"
                if text not in {"Success!", "Failed"}:
                    text = "…"
                self._show_round_overlay(text, snap)
        elif snap.state == GameState.PAUSED:
            self._pause_panel.show()
            self._pause_panel.raise_()
        self._play_state_audio(snap)
        self._sync_overlay_host_visibility()

    def _refresh_music_bar(self, snap) -> None:
        audio = self._audio_manager
        capture_count = 0
        for result in snap.round_results:
            if result.capture_path is not None:
                capture_count += 1
            capture_count += len(getattr(result, "capture_moments", ()) or ())
        if audio is None:
            self.music_status_label.setText("Music off")
            self.music_bar.update_playback(
                title="Music off",
                position_ms=0,
                duration_ms=0,
                playing=False,
                capture_count=capture_count,
            )
            return
        playing = audio.music_playing
        title = audio.music_track_name
        self.music_status_label.setText("Music on" if playing else "Music paused")
        self.music_bar.update_playback(
            title=title,
            position_ms=audio.music_position_ms(),
            duration_ms=audio.music_duration_ms(),
            playing=playing,
            capture_count=capture_count,
        )

    def _play_state_audio(self, snap) -> None:
        state = snap.state
        if state == self._last_played_state:
            return
        prev = self._last_played_state
        self._last_played_state = state
        audio = self._audio_manager
        if audio is None:
            return
        if prev == GameState.COUNTDOWN and state == GameState.ROUND_ACTIVE:
            audio.play("go")
        elif state == GameState.ROUND_SUCCESS:
            streak = snap.player.current_streak if snap.player is not None else 0
            if streak >= 2:
                audio.play("combo")
            else:
                audio.play("correct")
            if self._border_flash is not None:
                self._border_flash.flash_correct()
        elif state == GameState.ROUND_FAILED:
            audio.play("incorrect")
            if self._border_flash is not None:
                self._border_flash.flash_incorrect()

    def _celebrate_game_end(self) -> None:
        if self._game_end_celebrated:
            return
        self._game_end_celebrated = True
        if self._audio_manager is not None:
            self._audio_manager.play("victory")
        if bool(getattr(self.settings, "enable_confetti", True)):
            self._confetti.setGeometry(self.rect())
            self._confetti.start()

    def _hide_round_overlay(self) -> None:
        self._overlay_state_key = None
        self._round_overlay.hide()
        self._round_overlay.clear()

    def _show_round_overlay(self, text: str, snap) -> None:
        key = (str(snap.state.value if hasattr(snap.state, "value") else snap.state), text)
        if self._overlay_state_key == key and not self._round_overlay.isHidden():
            return
        self._overlay_state_key = key
        self.reaction_feedback.set_round_outcome(snap.state)
        self._round_overlay.setText(text)
        self._round_overlay.show()
        self._round_overlay.raise_()
        self._sync_overlay_host_visibility()

    def _on_pause(self) -> None:
        if self._game is None:
            return
        # Only pause during an active round — Success/Failed overlays must keep advancing.
        if self._game.state != GameState.ROUND_ACTIVE:
            return
        self._game.pause()
        if self._audio_manager is not None:
            self._audio_manager.pause_music()
        self._pause_panel.show()
        self._pause_panel.raise_()
        self._sync_overlay_host_visibility()

    def _on_resume(self) -> None:
        if self._game is not None:
            self._game.resume()
            if self._audio_manager is not None:
                self._audio_manager.resume_music()
            self._pause_panel.hide()
            self._sync_overlay_host_visibility()

    def _on_restart(self) -> None:
        if self._game is not None:
            self._game.restart()
            self._pause_panel.hide()
            self._hide_round_overlay()
            self._sync_overlay_host_visibility()
            self._camera_ready = True
            self._game.start_countdown()

    def _maybe_start_session_music(self) -> None:
        if not bool(getattr(self.settings, "enable_background_music", False)):
            return
        if not bool(getattr(self.settings, "music_start_on_game_begin", True)):
            return
        audio = self._audio_manager
        if audio is None:
            return
        audio.play_music(self.settings.background_music_path)

    def _maybe_stop_session_music(self) -> None:
        if not bool(getattr(self.settings, "music_stop_on_game_end", True)):
            return
        if self._audio_manager is not None:
            self._audio_manager.stop_music()

    def _on_main_menu(self) -> None:
        self.stop_session()
        if self._game is not None:
            self._game.return_to_menu()
        self.main_menu_requested.emit()

    def _should_enqueue_round_pdf(self) -> bool:
        if not self.settings.enable_pdf_export:
            return False
        if not self.settings.enable_pdf_generation:
            return False
        return bool(self.settings.pdf_after_each_round)

    def _drain_round_report_events(self) -> None:
        if self._game is None or self._report_worker is None:
            return
        if not self._should_enqueue_round_pdf():
            self._game.drain_events()
            return
        events = self._game.drain_events()
        snap = self._game.snapshot()
        for event in events:
            if event.name not in {"round_success", "round_timeout"}:
                continue
            if not snap.round_results:
                continue
            round_result = snap.round_results[-1]
            self._report_worker.enqueue_round(
                round_result,
                snap,
                self._report_config,
            )

    def stop_session(self) -> None:
        self._maybe_stop_session_music()
        self._tick.stop()
        if hasattr(self, "_confetti"):
            self._confetti.cleanup()
        # Persist whatever rounds finished if the window closes mid-session
        # (previously captures existed on disk but no session JSON / results).
        if self._game is not None:
            try:
                snap = self._game.snapshot()
                if (
                    snap.state != GameState.GAME_OVER
                    and bool(getattr(self._game.engine, "round_results", ()))
                ):
                    self._game.finish_and_save()
                else:
                    self._game.close_capture()
            except Exception:
                with contextlib.suppress(Exception):
                    self._game.close_capture()
        self._game = None
        self._camera_ready = False
        if self._report_worker is not None:
            self._report_worker.set_active_session(None)
        if self._worker is not None:
            self._worker.set_validation_enabled(False)
            self._worker.set_round_token(None)
