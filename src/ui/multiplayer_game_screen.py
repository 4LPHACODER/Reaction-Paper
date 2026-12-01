"""Competitive local multiplayer gameplay screen."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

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
from src.audio.audio_manager import AudioManager
from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult
from src.multiplayer.multiplayer_game_config import (
    MultiplayerCompetitionMode,
    MultiplayerGameConfig,
)
from src.multiplayer.multiplayer_game_engine import MultiplayerGameEngine
from src.multiplayer.multiplayer_game_state import MultiplayerGameState
from src.multiplayer.multiplayer_manager import MultiplayerManager
from src.results.multiplayer_game_result import MultiplayerGameResult
from src.ui.animations.animation_manager import AnimationManager
from src.ui.animations.confetti import ConfettiOverlay
from src.ui.camera_worker import CameraWorker
from src.ui.components.challenge_card import ChallengeCard
from src.ui.components.multiplayer_scoreboard import MultiplayerScoreboard
from src.ui.components.shared_countdown_widget import SharedCountdownWidget
from src.ui.components.webcam_preview_label import WebcamPreviewLabel
from src.ui.multiplayer_round_results import MultiplayerRoundResultsPanel
from src.ui.multiplayer_setup_screen import MultiplayerSetupPayload


@dataclass
class MultiplayerMatchContext:
    payload: MultiplayerSetupPayload
    group_consents: dict[str, bool] = field(default_factory=dict)


class MultiplayerGameScreen(QWidget):
    match_finished = Signal(object)
    main_menu_requested = Signal()
    detection_test_requested = Signal()
    camera_start_requested = Signal()

    TICK_MS = 33

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._worker: CameraWorker | None = None
        self._manager: MultiplayerManager | None = None
        self._engine: MultiplayerGameEngine | None = None
        self._config: MultiplayerGameConfig | None = None
        self._context: MultiplayerMatchContext | None = None
        self._camera_ready = False
        self._last_tick = time.monotonic()
        self._round_panel_visible = False
        self._audio_manager: AudioManager | None = None
        self._animation_manager: AnimationManager | None = None
        self._last_played_state: MultiplayerGameState | None = None

        self._tick = QTimer(self)
        self._tick.setInterval(self.TICK_MS)
        self._tick.timeout.connect(self._on_tick)
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(10)

        header = QHBoxLayout()
        self._mode_label = QLabel("Multiplayer")
        self._mode_label.setObjectName("SectionTitle")
        header.addWidget(self._mode_label)
        self._diff_label = QLabel("")
        self._diff_label.setObjectName("Muted")
        header.addWidget(self._diff_label)
        header.addStretch(1)
        self._round_header = QLabel("Round —")
        self._round_header.setObjectName("Muted")
        header.addWidget(self._round_header)
        pause_btn = QPushButton("Pause")
        pause_btn.clicked.connect(self._on_pause)
        header.addWidget(pause_btn)
        outer.addLayout(header)

        body = QHBoxLayout()
        left = QVBoxLayout()
        self._challenge = ChallengeCard()
        left.addWidget(self._challenge)
        self._countdown = SharedCountdownWidget()
        left.addWidget(self._countdown)
        self._timer_label = QLabel("—")
        self._timer_label.setObjectName("Muted")
        left.addWidget(self._timer_label)
        body.addLayout(left, stretch=2)

        preview_card = QFrame()
        preview_card.setObjectName("Card")
        pv = QVBoxLayout(preview_card)
        pv.addWidget(QLabel("Webcam", objectName="SectionTitle"))
        self._preview = WebcamPreviewLabel("Starting camera…")
        self._preview.setMinimumSize(480, 360)
        self._preview.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        pv.addWidget(self._preview, stretch=1)
        body.addWidget(preview_card, stretch=3)

        self._scoreboard = MultiplayerScoreboard()
        body.addWidget(self._scoreboard, stretch=1)
        outer.addLayout(body, stretch=1)

        self._overlay_host = QWidget(self)
        self._overlay_host.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._overlay_host.hide()
        overlay_layout = QStackedLayout(self._overlay_host)
        overlay_layout.setStackingMode(QStackedLayout.StackingMode.StackAll)

        self._pause_panel = QFrame(self._overlay_host)
        self._pause_panel.setObjectName("PausePanel")
        pause_layout = QVBoxLayout(self._pause_panel)
        pause_layout.addWidget(
            QLabel("Paused", objectName="AppTitle", alignment=Qt.AlignmentFlag.AlignCenter)
        )
        for text, slot in (
            ("Resume", self._on_resume),
            ("Detection Test", self.detection_test_requested.emit),
            ("Main Menu", self._on_main_menu),
        ):
            btn = QPushButton(text)
            if text == "Resume":
                btn.setObjectName("PrimaryButton")
            pause_layout.addWidget(btn)
            btn.clicked.connect(slot)
        self._pause_panel.hide()
        overlay_layout.addWidget(self._pause_panel)

        self._round_panel = MultiplayerRoundResultsPanel(self._overlay_host)
        self._round_panel.hide()
        self._round_panel.continue_requested.connect(self._on_round_continue)
        overlay_layout.addWidget(self._round_panel)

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
        self._scoreboard.set_animation_manager(manager, self.settings)
        self._countdown.set_animation_manager(manager)

    def set_camera_worker(self, worker: CameraWorker | None) -> None:
        self._worker = worker

    def begin_match(
        self,
        manager: MultiplayerManager,
        payload: MultiplayerSetupPayload,
    ) -> None:
        self._manager = manager
        self._config = MultiplayerGameConfig.from_settings(
            self.settings,
            mode=payload.mode,
            difficulty_level=payload.difficulty,
        )
        self._engine = MultiplayerGameEngine(self._config)
        session = manager.session
        if session is None:
            return
        names = [slot.player_name for slot in session.slots]
        consents = [slot.capture_consent for slot in session.slots]
        ids = [slot.player_id for slot in session.slots]
        colors = {slot.slot_number: slot.display_color for slot in session.slots}

        self._engine.start_match_setup()
        self._engine.configure_match(
            names,
            capture_consents=consents,
            player_ids=ids,
            session_id=session.session_id,
        )
        if self._worker is not None:
            self._worker.set_validation_params(
                self._config.difficulty.match_threshold,
                self._config.difficulty.expression_hold_ms,
            )
        if self._config.enable_pre_round_countdown:
            self._engine.start_countdown()
        else:
            self._engine.begin_round()

        self._context = MultiplayerMatchContext(
            payload=payload,
            group_consents={p.name: p.group_photo_consent for p in payload.players},
        )
        self._mode_label.setText(
            "Reaction Race" if payload.mode == MultiplayerCompetitionMode.RACE else "Survival"
        )
        self._diff_label.setText(payload.difficulty.value.title())

        snap = self._engine.snapshot()
        self._scoreboard.bind_players(
            snap.competitors,
            slot_colors=colors,
            mode=payload.mode,
            scoring=self._engine._scoring,  # noqa: SLF001
        )

        if self._config is not None:
            self._countdown.set_total_seconds(self._config.countdown_seconds)
        self._last_played_state = None
        self._camera_ready = False
        self._round_panel.hide()
        self._pause_panel.hide()
        self._sync_overlay()
        self._last_tick = time.monotonic()
        self._tick.start()
        self.camera_start_requested.emit()
        self._maybe_start_session_music()

    def stop_session(self) -> None:
        self._maybe_stop_session_music()
        self._tick.stop()
        if hasattr(self, "_confetti"):
            self._confetti.cleanup()
        self._engine = None
        self._manager = None
        self._round_panel.hide()
        self._pause_panel.hide()
        self._sync_overlay()

    def on_worker_status(self, status: str) -> None:
        if self._engine is None:
            return
        if status == "running" and not self._camera_ready:
            self._camera_ready = True
        if self._manager is not None:
            self._manager.apply_fair_play_policies(self._engine, camera_status=status)

    def on_multiplayer_result(self, result: object) -> None:
        if self._engine is None or not isinstance(result, MultiplayerDetectionResult):
            return
        if self._manager is not None:
            self._manager.apply_fair_play_policies(self._engine, frame=result)
        now = time.monotonic()
        state = self._engine.state
        if state != MultiplayerGameState.ROUND_ACTIVE:
            return
        for pr in result.player_results:
            self._engine.on_player_detection(pr, now=now)

    def on_frame_ready(self, rgb_frame: object, _result: object, _clean: object) -> None:
        if not isinstance(rgb_frame, np.ndarray):
            return
        h, w, c = rgb_frame.shape
        if c != 3:
            return
        image = QImage(rgb_frame.data, w, h, c * w, QImage.Format.Format_RGB888).copy()
        pix = QPixmap.fromImage(image)
        self._preview.setPixmap(
            pix.scaled(
                self._preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def _on_tick(self) -> None:
        if self._engine is None:
            return
        now = time.monotonic()
        delta = now - self._last_tick
        self._last_tick = now
        engine = self._engine
        snap = engine.snapshot()

        if snap.state == MultiplayerGameState.COUNTDOWN:
            engine.advance_countdown(delta)
            snap = engine.snapshot()

        if snap.state == MultiplayerGameState.ROUND_ACTIVE:
            engine.poll_round(now=now)
            snap = engine.snapshot()

        if snap.state in {
            MultiplayerGameState.RESULTS_READY,
            MultiplayerGameState.ROUND_TRANSITION,
        }:
            if snap.state == MultiplayerGameState.RESULTS_READY and not self._round_panel_visible:
                self._show_round_results()
            engine.advance_after_transition(now=now)
            snap = engine.snapshot()

        if snap.state == MultiplayerGameState.PAUSED:
            self._pause_panel.show()
            self._sync_overlay()

        if snap.state == MultiplayerGameState.GAME_OVER:
            self._tick.stop()
            self._maybe_stop_session_music()
            self._round_panel.hide()
            self._celebrate_match_end()
            result = engine.build_game_result()
            if isinstance(result, MultiplayerGameResult):
                self.match_finished.emit(result)
            return

        self._sync_worker(snap)
        self._refresh_ui(snap)

    def _sync_worker(self, snap) -> None:
        if self._worker is None or self._config is None:
            return
        active = snap.state == MultiplayerGameState.ROUND_ACTIVE
        self._worker.set_shared_target(snap.target_expression if active else None)
        self._worker.set_validation_enabled(active)
        token = str(snap.round_id) if snap.round_id and active else None
        self._worker.set_round_token(token)

    def _refresh_ui(self, snap) -> None:
        self._round_header.setText(f"Round {snap.round_number}/{snap.total_rounds}")
        self._challenge.set_expression(snap.target_expression)

        if snap.state == MultiplayerGameState.COUNTDOWN:
            self._countdown.set_remaining(snap.countdown_remaining)
            self._timer_label.setText("—")
        elif snap.state == MultiplayerGameState.ROUND_ACTIVE:
            self._countdown.hide()
            rem = snap.remaining_seconds
            self._timer_label.setText(f"{rem:.1f}s" if rem is not None else "—")
        else:
            self._countdown.hide()
            self._timer_label.setText("—")

        status_map = {c.player_id: snap.state.value for c in snap.competitors}
        self._scoreboard.refresh(snap.competitors, status_by_id=status_map)
        self._play_state_audio(snap)

    def _play_state_audio(self, snap) -> None:
        state = snap.state
        if state == self._last_played_state:
            return
        prev = self._last_played_state
        self._last_played_state = state
        audio = self._audio_manager
        if audio is None:
            return
        if prev == MultiplayerGameState.COUNTDOWN and state == MultiplayerGameState.ROUND_ACTIVE:
            audio.play("go")
        elif state == MultiplayerGameState.RESULTS_READY:
            audio.play("round_complete")

    def _celebrate_match_end(self) -> None:
        if self._audio_manager is not None:
            self._audio_manager.play("victory")
        if bool(getattr(self.settings, "enable_confetti", True)):
            self._confetti.setGeometry(self.rect())
            self._confetti.start()

    def _show_round_results(self) -> None:
        if self._engine is None:
            return
        round_result = self._engine._current_round_result  # noqa: SLF001
        self._round_panel.show_round(round_result)
        self._round_panel.show()
        self._round_panel_visible = True
        self._sync_overlay()

    def _on_round_continue(self) -> None:
        if self._engine is not None:
            self._engine.acknowledge_round_results(time.monotonic())
        self._round_panel.hide()
        self._round_panel_visible = False
        self._sync_overlay()

    def _maybe_start_session_music(self) -> None:
        if not bool(getattr(self.settings, "enable_background_music", False)):
            return
        if not bool(getattr(self.settings, "music_start_on_game_begin", True)):
            return
        if self._audio_manager is not None:
            self._audio_manager.play_music(self.settings.background_music_path)

    def _maybe_stop_session_music(self) -> None:
        if not bool(getattr(self.settings, "music_stop_on_game_end", True)):
            return
        if self._audio_manager is not None:
            self._audio_manager.stop_music()

    def _on_pause(self) -> None:
        if self._engine is None:
            return
        if self._engine.state != MultiplayerGameState.ROUND_ACTIVE:
            return
        self._engine.pause()
        if self._audio_manager is not None:
            self._audio_manager.pause_music()
        self._pause_panel.show()
        self._sync_overlay()

    def _on_resume(self) -> None:
        if self._engine is not None:
            self._engine.resume()
        if self._audio_manager is not None:
            self._audio_manager.resume_music()
        self._pause_panel.hide()
        self._sync_overlay()

    def _on_main_menu(self) -> None:
        self.stop_session()
        self.main_menu_requested.emit()

    def _sync_overlay(self) -> None:
        need = (not self._pause_panel.isHidden()) or (not self._round_panel.isHidden())
        self._overlay_host.setVisible(need)
        if need:
            self._overlay_host.raise_()
