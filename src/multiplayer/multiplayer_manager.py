"""High-level orchestration for local multiplayer detection testing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any
from uuid import UUID

if TYPE_CHECKING:
    pass

from src.ai.face_observation import FaceObservation
from src.ai.player_expression_processor import PlayerExpressionProcessor
from src.ai.tracked_face import TrackedFace
from src.core.enums import ExpressionLabel, TrackingState, ValidationStatus
from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult
from src.multiplayer.multiplayer_session import MultiplayerSession, PlayerRegistration
from src.multiplayer.multiplayer_state import MultiplayerState
from src.multiplayer.player_assignment import PlayerAssignment
from src.multiplayer.player_detection_result import PlayerDetectionResult
from src.multiplayer.player_readiness import update_all_readiness
from src.multiplayer.player_slot import AssignmentStatus

if TYPE_CHECKING:
    from src.multiplayer.multiplayer_game_engine import MultiplayerGameEngine


@dataclass
class MultiplayerManager:
    """Wire session state, assignment, readiness, and per-slot AI processors."""

    config: MultiplayerConfig
    settings: Any | None = None
    session: MultiplayerSession | None = None
    assignment: PlayerAssignment = field(default_factory=PlayerAssignment)
    _processors: dict[int, PlayerExpressionProcessor] = field(default_factory=dict, repr=False)
    _shared_target: ExpressionLabel | None = field(default=None, repr=False)
    _per_slot_targets: dict[int, ExpressionLabel] = field(default_factory=dict, repr=False)
    _frame_id: int = field(default=0, repr=False)

    def register_players(self, registrations: list[PlayerRegistration]) -> MultiplayerSession:
        self.session = MultiplayerSession.create_from_registrations(registrations, self.config)
        self.assignment = PlayerAssignment(
            mirror_preview=self.config.camera_mirror,
            min_stable_frames=self.config.tracking_min_stable_frames,
        )
        self._processors.clear()
        for slot in self.session.slots:
            self._processors[slot.slot_number] = self._build_processor()
        return self.session

    def start_camera_phase(self) -> None:
        if self.session is None:
            raise RuntimeError("No active multiplayer session")
        self.session.transition(MultiplayerState.CAMERA_INITIALIZING)
        self.session.transition(MultiplayerState.WAITING_FOR_PLAYERS)
        self.session.transition(MultiplayerState.ASSIGNING_PLAYERS)

    def auto_assign(self, tracks: tuple[TrackedFace, ...]) -> int:
        if self.session is None:
            return 0
        if not self.config.enable_automatic_player_assignment:
            return 0
        count = self.assignment.auto_assign_left_to_right(self.session.slots, tracks)
        self._sync_tracking(tracks)
        return count

    def confirm_assignments(self) -> None:
        if self.session is None:
            return
        if self.config.lock_player_assignment:
            self.assignment.lock_assignments(self.session.slots)
        self.session.assignments_confirmed = True
        self.session.transition(MultiplayerState.CALIBRATING)

    def enter_ready(self) -> None:
        if self.session is None:
            return
        self.session.transition(MultiplayerState.READY)

    def enter_detection_test(self) -> None:
        if self.session is None:
            return
        self.session.transition(MultiplayerState.DETECTION_TEST)

    def set_shared_target(self, expression: ExpressionLabel | None) -> None:
        self._shared_target = expression
        self._per_slot_targets.clear()
        for proc in self._processors.values():
            proc.set_target(expression)

    def set_slot_target(self, slot_number: int, expression: ExpressionLabel | None) -> None:
        self._per_slot_targets[slot_number] = expression
        proc = self._processors.get(slot_number)
        if proc is not None:
            proc.set_target(expression)

    def manual_assign(
        self,
        slot_number: int,
        track_id: UUID,
        tracks: tuple[TrackedFace, ...],
    ) -> None:
        if self.session is None or not self.config.enable_manual_player_assignment:
            return
        self.assignment.assign_track(
            self.session.slots,
            slot_number=slot_number,
            track_id=track_id,
            tracks=tracks,
        )
        if self.config.reset_validation_on_reassignment:
            proc = self._processors.get(slot_number)
            if proc is not None:
                proc.reset()

    def update_from_tracks(
        self,
        tracks: tuple[TrackedFace, ...],
        observations: tuple[FaceObservation, ...],
        *,
        timestamp: float,
        inference_time_ms: float = 0.0,
        processing_fps: float = 0.0,
    ) -> MultiplayerDetectionResult | None:
        if self.session is None:
            return None

        self._frame_id += 1
        track_by_id = {t.track_id: t for t in tracks}

        reassignment = any(
            slot.assigned_track_id is not None
            and (t := track_by_id.get(slot.assigned_track_id)) is not None
            and t.tracking_state in (TrackingState.REASSIGNMENT_REQUIRED, TrackingState.AMBIGUOUS)
            for slot in self.session.slots
        )
        if reassignment and self.session.state == MultiplayerState.DETECTION_TEST:
            self.session.transition(MultiplayerState.REASSIGNMENT_REQUIRED)

        self._sync_tracking(tracks)
        all_ready = update_all_readiness(
            self.session.slots,
            tracks,
            config=self.config,
            timestamp=timestamp,
        )

        player_results: list[PlayerDetectionResult] = []
        for slot in self.session.slots:
            track = track_by_id.get(slot.assigned_track_id) if slot.assigned_track_id else None
            obs = None
            if track and track.current_observation is not None:
                obs = track.current_observation
            tracking_ok = (
                track is not None
                and track.tracking_state
                in (TrackingState.TRACKED, TrackingState.TENTATIVE, TrackingState.OCCLUDED)
                and obs is not None
            )
            target = self._target_for_slot(slot.slot_number)
            proc = self._processors.get(slot.slot_number)
            if proc is None:
                continue
            if not tracking_ok and self.config.reset_validation_on_track_lost:
                proc.reset()

            outcome = proc.process(obs, target, tracking_ok=tracking_ok, timestamp=timestamp)
            slot.current_expression = outcome.detected_expression
            slot.expression_match_score = outcome.match_score
            slot.validation_status = outcome.validation_status
            slot.hold_duration_ms = outcome.hold_duration_ms

            box = obs.bounding_box if obs else None
            player_results.append(
                PlayerDetectionResult(
                    session_id=self.session.session_id,
                    player_id=slot.player_id,
                    player_name=slot.player_name,
                    slot_number=slot.slot_number,
                    track_id=slot.assigned_track_id,
                    frame_id=self._frame_id,
                    timestamp=timestamp,
                    face_detected=obs is not None,
                    tracking_state=track.tracking_state if track else TrackingState.NEW,
                    bounding_box=box,
                    target_expression=target,
                    detected_expression=outcome.detected_expression,
                    expression_scores=outcome.expression_scores,
                    match_score=outcome.match_score,
                    validation_status=outcome.validation_status,
                    hold_duration_ms=outcome.hold_duration_ms,
                    is_ready=slot.is_ready,
                    capture_consent=slot.capture_consent,
                )
            )

        tracking_warning = None
        if reassignment:
            tracking_warning = "Reassignment required for one or more players"
        elif not all_ready and self.session.state == MultiplayerState.CALIBRATING:
            tracking_warning = "Waiting for all players to become ready"

        return MultiplayerDetectionResult(
            session_id=self.session.session_id,
            frame_id=self._frame_id,
            timestamp=timestamp,
            registered_player_count=len(self.session.slots),
            detected_face_count=len(observations),
            assigned_player_count=self.session.assigned_count(),
            ready_player_count=self.session.ready_count(),
            all_players_ready=all_ready,
            tracking_warning=tracking_warning,
            inference_time_ms=inference_time_ms,
            processing_fps=processing_fps,
            player_results=tuple(player_results),
        )

    _CAMERA_OK_STATUSES = frozenset({"running", "starting", "ready"})

    def apply_fair_play_policies(
        self,
        engine: MultiplayerGameEngine,
        *,
        camera_status: str | None = None,
        frame: MultiplayerDetectionResult | None = None,
    ) -> None:
        """Honor multiplayer fair-play settings via pause or round invalidation."""
        from src.multiplayer.multiplayer_game_state import MultiplayerGameState

        if engine.state != MultiplayerGameState.ROUND_ACTIVE:
            return
        if (
            self.config.pause_on_camera_error
            and camera_status is not None
            and camera_status not in self._CAMERA_OK_STATUSES
        ):
            engine.pause()
            return
        if (
            self.config.pause_on_tracking_ambiguity
            and frame is not None
            and self._frame_has_tracking_ambiguity(frame)
        ):
            engine.invalidate_round(reason="tracking_ambiguity")

    def _frame_has_tracking_ambiguity(self, frame: MultiplayerDetectionResult) -> bool:
        if frame.tracking_warning:
            return True
        return any(
            pr.validation_status
            in {ValidationStatus.AMBIGUOUS, ValidationStatus.MULTIPLE_FACES}
            for pr in frame.player_results
        )

    def _target_for_slot(self, slot_number: int) -> ExpressionLabel | None:
        if slot_number in self._per_slot_targets:
            return self._per_slot_targets[slot_number]
        return self._shared_target

    def _sync_tracking(self, tracks: tuple[TrackedFace, ...]) -> None:
        if self.session is None:
            return
        track_by_id = {t.track_id: t for t in tracks}
        for slot in self.session.slots:
            track = track_by_id.get(slot.assigned_track_id) if slot.assigned_track_id else None
            if track is None:
                continue
            slot.tracking_status = track.tracking_state
            if track.tracking_state in (
                TrackingState.AMBIGUOUS,
                TrackingState.REASSIGNMENT_REQUIRED,
            ):
                slot.assignment_status = AssignmentStatus.AMBIGUOUS

    def _build_processor(self) -> PlayerExpressionProcessor:
        if self.settings is not None:
            processor = PlayerExpressionProcessor.from_settings(self.settings)
            processor.validator.hold_ms = self.config.expression_hold_ms
            return processor
        return PlayerExpressionProcessor.from_thresholds(
            thresholds={
                ExpressionLabel.SMILE: self.config.smile_threshold,
                ExpressionLabel.SAD: self.config.sad_threshold,
                ExpressionLabel.SCREAM: self.config.scream_threshold,
                ExpressionLabel.ANGRY: self.config.angry_threshold,
            },
            enabled_expressions=self.config.enabled_expressions,
            smoothing_window=self.config.smoothing_window,
            match_threshold=self.config.match_threshold,
            hold_ms=self.config.expression_hold_ms,
            enable_hysteresis=self.config.enable_expression_hysteresis,
            hysteresis_exit_delta=self.config.expression_hysteresis_exit_delta,
        )
