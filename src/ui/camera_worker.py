"""Background camera + AI processing worker for the PySide6 UI."""

from __future__ import annotations

import time
from typing import Any

import numpy as np
from PySide6.QtCore import QMutex, QMutexLocker, QThread, Signal

from config.settings import Settings
from src.ai.detection_result import BoundingBox, DetectionResult
from src.ai.expression_runtime import build_classifier, build_validator
from src.ai.face_detector import FaceDetector
from src.ai.gesture_validator import ValidationOutcome
from src.ai.hybrid_expression_classifier import (
    HybridClassificationOutcome,
    HybridExpressionClassifier,
)
from src.ai.landmark_geometry import extract_geometry_features
from src.ai.multi_face_tracker import MultiFaceTracker
from src.ai.target_expression_validator import TargetExpressionValidator
from src.camera.frame_processor import FrameProcessor
from src.camera.webcam import Webcam
from src.core.enums import ExpressionLabel, TrackingStatus, ValidationStatus
from src.core.exceptions import (
    CameraDisconnectedError,
    CameraError,
    FaceDetectionError,
    ModelError,
    ReactionPaperError,
)
from src.multiplayer.multiplayer_manager import MultiplayerManager
from src.utils.logger import get_logger

logger = get_logger("camera_worker")


class CameraWorker(QThread):
    """Capture frames, run AI, and emit annotated preview frames."""

    # annotated RGB, DetectionResult, clean BGR (no overlay)
    frame_ready = Signal(object, object, object)
    multiplayer_result_ready = Signal(object)
    status_changed = Signal(str)
    error_occurred = Signal(str)
    model_status_changed = Signal(bool, str)

    def __init__(self, settings: Settings, parent: Any = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._mutex = QMutex()
        self._running = False
        self._draw_landmarks = settings.enable_face_landmarks
        self._draw_bbox = settings.enable_face_bounding_box
        self._show_debug = settings.show_debug_panel
        self._target = ExpressionLabel.SMILE
        self._validation_enabled = True
        self._round_token: str | None = None
        self._webcam: Webcam | None = None
        self._detector: FaceDetector | None = None
        self._classifier = build_classifier(settings)
        self._use_hybrid = settings.enable_hybrid_expression_classifier
        self._use_target_aware = settings.enable_target_aware_validation
        self._last_inference_ms: float = 0.0
        self._validator = build_validator(settings)
        self._validator.set_target(self._target)
        self._latest_frame: np.ndarray | None = None
        self._frame_processor = FrameProcessor()
        self._pipeline_mode = "single"
        self._multiplayer_manager: MultiplayerManager | None = None
        self._multi_tracker: MultiFaceTracker | None = None
        self._slot_colors: dict[int, str] = {}

    def set_target_expression(self, expression: ExpressionLabel | None) -> None:
        with QMutexLocker(self._mutex):
            new_target = expression or ExpressionLabel.SMILE
            target_changed = new_target != self._target
            self._target = new_target
            self._validator.set_target(expression)
            # Only reset smoothing when the challenge changes — GameScreen
            # calls this every tick and clearing history made faces unplayable.
            if target_changed:
                self._classifier.reset()

    def set_validation_params(self, match_threshold: float, hold_ms: int) -> None:
        """Update hold/threshold. Only resets hold when values actually change.

        Game screens historically called this every tick; resetting hold every
        call made CORRECT unreachable and forced all-timeout games.
        """
        with QMutexLocker(self._mutex):
            new_hold = max(0, int(hold_ms))
            new_threshold = float(match_threshold)
            if isinstance(self._validator, TargetExpressionValidator):
                prev_threshold = float(
                    getattr(self._validator, "legacy_match_threshold", self._validator.match_threshold)
                )
                prev_hold = int(self._validator.hold_ms)
                changed = prev_threshold != new_threshold or prev_hold != new_hold
                self._validator.legacy_match_threshold = new_threshold
                # Target-aware mode keeps per-expression thresholds; difficulty
                # match_threshold only informs the legacy fallback field.
            else:
                prev_threshold = float(self._validator.match_threshold)
                prev_hold = int(self._validator.hold_ms)
                changed = prev_threshold != new_threshold or prev_hold != new_hold
                self._validator.match_threshold = new_threshold
            self._validator.hold_ms = new_hold
            if changed:
                self._validator.reset_hold()

    def set_validation_enabled(self, enabled: bool) -> None:
        with QMutexLocker(self._mutex):
            self._validation_enabled = bool(enabled)
            if not enabled:
                self._validator.reset_hold()

    def set_round_token(self, token: str | None) -> None:
        with QMutexLocker(self._mutex):
            self._round_token = token

    def set_draw_landmarks(self, enabled: bool) -> None:
        with QMutexLocker(self._mutex):
            self._draw_landmarks = enabled

    def set_draw_bounding_box(self, enabled: bool) -> None:
        with QMutexLocker(self._mutex):
            self._draw_bbox = enabled

    def set_show_debug(self, enabled: bool) -> None:
        with QMutexLocker(self._mutex):
            self._show_debug = enabled

    def apply_session_thresholds(self, thresholds: dict[ExpressionLabel, float] | None) -> None:
        """Apply single-player session calibration thresholds (not used in multiplayer)."""
        if not thresholds:
            return
        with QMutexLocker(self._mutex):
            self._classifier.thresholds.update(thresholds)
            if isinstance(self._validator, TargetExpressionValidator):
                self._validator.expression_match_thresholds.update(thresholds)

    def apply_neutral_baseline(self, baseline: dict[str, float] | None) -> None:
        """Session-scoped neutral blendshape baseline for hybrid scoring."""
        if not baseline or not self.settings.enable_neutral_baseline:
            return
        with QMutexLocker(self._mutex):
            if isinstance(self._classifier, HybridExpressionClassifier):
                self._classifier.set_neutral_baseline(baseline)

    def stop(self) -> None:
        with QMutexLocker(self._mutex):
            self._running = False

    def join(self, timeout_ms: int = 5000) -> bool:
        """Wait for the worker thread; log on timeout without ``terminate()``."""
        stopped = self.wait(timeout_ms)
        if not stopped:
            logger.warning("Camera worker did not stop within %sms (no terminate)", timeout_ms)
        return stopped

    def set_pipeline_mode(self, mode: str) -> None:
        mode = "multi" if mode == "multi" else "single"
        with QMutexLocker(self._mutex):
            if mode == self._pipeline_mode:
                return
            self._pipeline_mode = mode
            if mode == "multi":
                self._enter_multi_locked()
            else:
                self._enter_single_locked()

    def _make_multi_tracker(self, *, min_stable_frames: int, max_tracks: int) -> MultiFaceTracker:
        lost_timeout_s = max(0.001, self.settings.tracking_lost_timeout_ms / 1000.0)
        return MultiFaceTracker(
            min_stable_frames=min_stable_frames,
            max_tracks=max_tracks,
            max_missed_frames=self.settings.tracking_max_missed_frames,
            lost_timeout_s=lost_timeout_s,
            max_center_distance=self.settings.tracking_max_center_distance,
            min_iou=self.settings.tracking_iou_threshold,
            iou_weight=self.settings.tracking_iou_weight,
            distance_weight=self.settings.tracking_distance_weight,
            ambiguity_margin=self.settings.tracking_ambiguity_margin,
        )

    def bind_multiplayer_manager(self, manager: MultiplayerManager | None) -> None:
        with QMutexLocker(self._mutex):
            self._multiplayer_manager = manager
            if manager is not None and self._multi_tracker is None:
                self._multi_tracker = self._make_multi_tracker(
                    min_stable_frames=manager.config.tracking_min_stable_frames,
                    max_tracks=manager.config.max_faces,
                )
            if manager is not None and manager.session is not None:
                self._slot_colors = {s.slot_number: s.display_color for s in manager.session.slots}

    def set_slot_targets(self, mapping: dict[int, ExpressionLabel | None]) -> None:
        if self._multiplayer_manager is None:
            return
        for slot, expr in mapping.items():
            self._multiplayer_manager.set_slot_target(slot, expr)

    def set_shared_target(self, expression: ExpressionLabel | None) -> None:
        if self._multiplayer_manager is not None:
            self._multiplayer_manager.set_shared_target(expression)

    def set_individual_targets(self, mapping: dict[int, ExpressionLabel | None]) -> None:
        if self._multiplayer_manager is None:
            return
        self._multiplayer_manager.set_shared_target(None)
        for slot, expr in mapping.items():
            self._multiplayer_manager.set_slot_target(slot, expr)

    def _enter_multi_locked(self) -> None:
        max_faces = self.settings.multiplayer_max_faces
        if self._detector is not None and self._detector.is_ready:
            self._detector.reconfigure_max_faces(max_faces)
        if self._multi_tracker is None and self._multiplayer_manager is not None:
            self._multi_tracker = self._make_multi_tracker(
                min_stable_frames=self._multiplayer_manager.config.tracking_min_stable_frames,
                max_tracks=max_faces,
            )
        elif self._multi_tracker is not None:
            self._multi_tracker.reset()

    def _enter_single_locked(self) -> None:
        max_faces = getattr(self.settings, "single_player_max_faces", self.settings.max_faces)
        if self._detector is not None and self._detector.is_ready:
            self._detector.reconfigure_max_faces(max_faces)
        self._classifier.reset()
        self._validator.reset_hold()
        self._multi_tracker = None

    def run(self) -> None:
        with QMutexLocker(self._mutex):
            self._running = True

        try:
            self._initialize_pipeline()
            self._process_loop()
        except ReactionPaperError as exc:
            logger.error("Camera worker failed: %s", exc)
            self.error_occurred.emit(str(exc))
            self.status_changed.emit("error")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Unexpected camera worker failure")
            self.error_occurred.emit(f"Unexpected worker failure: {exc}")
            self.status_changed.emit("error")
        finally:
            self._shutdown_pipeline()
            self.status_changed.emit("stopped")

    def _initialize_pipeline(self) -> None:
        self.status_changed.emit("starting")
        init_faces = (
            self.settings.multiplayer_max_faces
            if self._pipeline_mode == "multi"
            else getattr(self.settings, "single_player_max_faces", self.settings.max_faces)
        )
        self._detector = FaceDetector(
            self.settings.face_model_path,
            max_faces=init_faces,
            min_face_detection_confidence=self.settings.face_detection_confidence,
            min_face_presence_confidence=self.settings.face_presence_confidence,
            min_tracking_confidence=self.settings.tracking_confidence,
            output_blendshapes=self.settings.enable_blendshapes,
        )
        try:
            self._detector.initialize()
            self.model_status_changed.emit(True, "Model loaded")
        except ModelError as exc:
            self.model_status_changed.emit(False, str(exc))
            raise

        self._webcam = Webcam(
            self.settings.camera_index,
            width=self.settings.camera_width,
            height=self.settings.camera_height,
            fps=self.settings.camera_fps,
            mirror=self.settings.camera_mirror,
            backend=self.settings.camera_backend,
        )
        self._webcam.open()
        self.status_changed.emit("running")

    def _target_fps(self, pipeline_mode: str) -> int:
        if pipeline_mode == "multi":
            return max(1, self.settings.multiplayer_ai_target_fps)
        return max(1, self.settings.ai_target_fps)

    def _processing_interval(self, pipeline_mode: str) -> float:
        if self.settings.enable_adaptive_ai_fps and self._last_inference_ms > 0.0:
            min_iv = 1.0 / max(1, self.settings.ai_max_processing_fps)
            max_iv = 1.0 / max(1, self.settings.ai_min_processing_fps)
            desired = max(self._last_inference_ms / 1000.0, min_iv)
            return min(max_iv, max(min_iv, desired))
        return 1.0 / self._target_fps(pipeline_mode)

    def _result_is_stale(self, frame_captured_at: float, now: float) -> bool:
        if not self.settings.ai_drop_stale_frames:
            return False
        if frame_captured_at <= 0.0:
            return False
        age_ms = max(0.0, (now - frame_captured_at) * 1000.0)
        return age_ms > float(self.settings.ai_max_result_age_ms)

    def _shutdown_pipeline(self) -> None:
        # Close MediaPipe before releasing OpenCV capture to avoid finalize races.
        if self._detector is not None:
            self._detector.close()
            self._detector = None
        if self._webcam is not None:
            self._webcam.release()
            self._webcam = None
        self._classifier.reset()
        self._validator.reset_hold()
        self._latest_frame = None
        if self._multi_tracker is not None:
            self._multi_tracker.reset()

    def _process_loop(self) -> None:
        assert self._webcam is not None
        assert self._detector is not None

        processed = 0
        fps_window_start = time.monotonic()
        processing_fps = 0.0

        while True:
            with QMutexLocker(self._mutex):
                if not self._running:
                    break
                draw_landmarks = self._draw_landmarks
                draw_bbox = self._draw_bbox
                show_debug = self._show_debug
                target = self._target
                validation_enabled = self._validation_enabled
                round_token = self._round_token
                pipeline_mode = self._pipeline_mode
                mp_manager = self._multiplayer_manager
                mp_tracker = self._multi_tracker
                slot_colors = dict(self._slot_colors)

            loop_started = time.monotonic()
            try:
                ok, frame_bgr = self._webcam.read()
            except CameraDisconnectedError as exc:
                self.error_occurred.emit(str(exc))
                self.status_changed.emit("disconnected")
                break
            except CameraError as exc:
                self.error_occurred.emit(str(exc))
                break

            if not ok or frame_bgr is None:
                continue

            frame_captured_at = time.time()
            # Keep only the latest frame conceptually (size-1 overwrite).
            self._latest_frame = frame_bgr
            frame_bgr = self._latest_frame
            clean_bgr = frame_bgr.copy()
            rgb = self._frame_processor.to_rgb(frame_bgr)

            if pipeline_mode == "multi" and mp_manager is not None and mp_tracker is not None:
                self._process_multi_frame(
                    frame_bgr=frame_bgr,
                    clean_bgr=clean_bgr,
                    rgb=rgb,
                    draw_bbox=draw_bbox,
                    show_debug=show_debug,
                    target=target,
                    manager=mp_manager,
                    tracker=mp_tracker,
                    slot_colors=slot_colors,
                    processing_fps=processing_fps,
                    processed_counter=(processed, fps_window_start),
                    frame_captured_at=frame_captured_at,
                )
                processed += 1
                elapsed = time.monotonic() - fps_window_start
                if elapsed >= 1.0:
                    processing_fps = processed / elapsed
                    processed = 0
                    fps_window_start = time.monotonic()
                spent = time.monotonic() - loop_started
                remaining = self._processing_interval(pipeline_mode) - spent
                if remaining > 0:
                    time.sleep(remaining)
                continue

            inference_started = time.perf_counter()
            try:
                detection = self._detector.detect(rgb, int(time.monotonic() * 1000))
            except FaceDetectionError as exc:
                logger.warning("Detection error: %s", exc)
                result = DetectionResult.empty(
                    timestamp=time.time(),
                    target_expression=target,
                    tracking_status=TrackingStatus.LOST,
                    validation_status=ValidationStatus.NO_FACE,
                    processing_fps=processing_fps,
                )
                annotated = self._frame_processor.annotate(
                    frame_bgr,
                    result,
                    draw_landmarks=False,
                    draw_bounding_box=False,
                    show_score=self.settings.show_ai_match_score,
                    show_fps=self.settings.show_fps,
                    mirrored=self.settings.camera_mirror,
                    show_debug_labels=show_debug,
                )
                self.frame_ready.emit(self._frame_processor.to_rgb(annotated), result, clean_bgr)
                continue

            inference_ms = (time.perf_counter() - inference_started) * 1000.0
            self._last_inference_ms = inference_ms
            face_count = detection.face_count
            hybrid_meta: HybridClassificationOutcome | None = None
            if self._use_hybrid and isinstance(self._classifier, HybridExpressionClassifier):
                hybrid_meta = self._classifier.classify(
                    detection.blendshapes,
                    face_count=face_count,
                    landmarks=detection.landmarks,
                    geometry=extract_geometry_features(detection.landmarks),
                )
                classification = hybrid_meta
            else:
                classification = self._classifier.classify(
                    detection.blendshapes,
                    face_count=face_count,
                )
            target_score = (
                classification.scores.get(target.value, 0.0) if target is not None else 0.0
            )
            if validation_enabled:
                if self._use_target_aware and isinstance(
                    self._validator, TargetExpressionValidator
                ):
                    validation = self._validator.validate(
                        detected=classification.label,
                        match_score=classification.match_score,
                        target_score=target_score,
                        expression_scores=classification.scores,
                        face_detected=face_count > 0,
                        face_count=face_count,
                        is_ambiguous=classification.is_ambiguous,
                        sad_pattern=hybrid_meta.sad_pattern if hybrid_meta else "none",
                        pattern_flags=hybrid_meta.pattern_flags if hybrid_meta else None,
                    )
                else:
                    validation = self._validator.validate(
                        detected=classification.label,
                        match_score=target_score,
                        face_detected=face_count > 0,
                        face_count=face_count,
                        is_ambiguous=classification.is_ambiguous,
                    )
            else:
                self._validator.reset_hold()
                validation = ValidationOutcome(
                    status=ValidationStatus.IDLE,
                    hold_duration_ms=0.0,
                    hold_progress=0.0,
                    is_stable=False,
                    match_score=target_score,
                )
            displayed_match = target_score

            tracking = (
                TrackingStatus.TRACKING
                if face_count == 1
                else TrackingStatus.SEARCHING
                if face_count == 0
                else TrackingStatus.TRACKING
            )

            processed += 1
            elapsed = time.monotonic() - fps_window_start
            if elapsed >= 1.0:
                processing_fps = processed / elapsed
                processed = 0
                fps_window_start = time.monotonic()

            debug: dict[str, Any] = {}
            if show_debug:
                debug = {
                    "camera": self._webcam.get_properties(),
                    "ambiguous": classification.is_ambiguous,
                }
            if hybrid_meta is not None:
                debug.update(
                    {
                        "hybrid": True,
                        "sad_pattern": hybrid_meta.sad_pattern,
                        "pattern_flags": dict(hybrid_meta.pattern_flags),
                        "reject_hints": list(hybrid_meta.reject_hints),
                        "reject_reason": getattr(validation, "reject_reason", None),
                        "hybrid_scores": dict(hybrid_meta.scores),
                        "target_match_threshold": (
                            self._validator.match_threshold_for(target)
                            if isinstance(self._validator, TargetExpressionValidator)
                            else self._validator.match_threshold
                        ),
                    }
                )
            if round_token is not None:
                debug["round_token"] = round_token
                debug["round_id"] = round_token

            now_ts = time.time()
            result = DetectionResult(
                timestamp=frame_captured_at,
                face_detected=face_count > 0,
                face_count=face_count,
                tracking_status=tracking,
                bounding_box=detection.bounding_box,
                landmarks=detection.landmarks if draw_landmarks else (),
                blendshapes=detection.blendshapes if show_debug else {},
                detected_expression=classification.label,
                expression_scores=classification.scores,
                match_score=displayed_match,
                target_expression=target,
                validation_status=validation.status,
                hold_duration_ms=validation.hold_duration_ms,
                hold_progress=validation.hold_progress,
                inference_time_ms=inference_ms,
                processing_fps=processing_fps or self._webcam.actual_fps,
                is_stable=validation.is_stable,
                debug=debug,
            )

            if self._result_is_stale(frame_captured_at, now_ts):
                spent = time.monotonic() - loop_started
                remaining = self._processing_interval(pipeline_mode) - spent
                if remaining > 0:
                    time.sleep(remaining)
                continue

            annotated_bgr = self._frame_processor.annotate(
                frame_bgr,
                result,
                draw_landmarks=draw_landmarks and show_debug,
                draw_bounding_box=draw_bbox,
                show_score=self.settings.show_ai_match_score,
                show_fps=self.settings.show_fps,
                mirrored=self.settings.camera_mirror,
                show_debug_labels=show_debug,
            )
            self.frame_ready.emit(self._frame_processor.to_rgb(annotated_bgr), result, clean_bgr)

            spent = time.monotonic() - loop_started
            remaining = self._processing_interval(pipeline_mode) - spent
            if remaining > 0:
                time.sleep(remaining)

    def _process_multi_frame(
        self,
        *,
        frame_bgr: np.ndarray,
        clean_bgr: np.ndarray,
        rgb: np.ndarray,
        draw_bbox: bool,
        show_debug: bool,
        target: ExpressionLabel,
        manager: MultiplayerManager,
        tracker: MultiFaceTracker,
        slot_colors: dict[int, str],
        processing_fps: float,
        processed_counter: tuple[int, float],
        frame_captured_at: float,
    ) -> None:
        del processed_counter
        assert self._detector is not None
        inference_started = time.perf_counter()
        timestamp = frame_captured_at
        try:
            detection = self._detector.detect(rgb, int(time.monotonic() * 1000))
        except FaceDetectionError as exc:
            logger.warning("Multi detection error: %s", exc)
            empty = DetectionResult.empty(
                timestamp=timestamp,
                target_expression=target,
                tracking_status=TrackingStatus.LOST,
                validation_status=ValidationStatus.NO_FACE,
                processing_fps=processing_fps,
            )
            self.frame_ready.emit(self._frame_processor.to_rgb(frame_bgr), empty, clean_bgr)
            return

        inference_ms = (time.perf_counter() - inference_started) * 1000.0
        self._last_inference_ms = inference_ms
        observations = detection.faces
        tracks = tracker.update(observations, timestamp)
        fps = processing_fps or (self._webcam.actual_fps if self._webcam else 0.0)
        mp_result = manager.update_from_tracks(
            tracks,
            observations,
            timestamp=timestamp,
            inference_time_ms=inference_ms,
            processing_fps=fps,
        )
        if mp_result is None:
            return

        if self._result_is_stale(frame_captured_at, time.time()):
            return

        assigned_tracks = {
            pr.track_id for pr in mp_result.player_results if pr.track_id is not None
        }
        unassigned: list[BoundingBox] = []
        for track in tracks:
            if track.current_bounding_box and track.track_id not in assigned_tracks:
                unassigned.append(track.current_bounding_box)

        annotated_bgr = self._frame_processor.annotate_multiplayer(
            frame_bgr,
            mp_result,
            slot_colors=slot_colors,
            unassigned_boxes=tuple(unassigned),
            draw_bounding_box=draw_bbox,
            show_score=self.settings.show_ai_match_score,
            show_fps=self.settings.show_fps,
        )

        representative = self._representative_detection(
            mp_result,
            target,
            inference_ms,
            fps,
            show_debug,
            hold_ms=self.settings.multiplayer_expression_hold_ms,
        )
        self.frame_ready.emit(
            self._frame_processor.to_rgb(annotated_bgr),
            representative,
            clean_bgr,
        )
        self.multiplayer_result_ready.emit(mp_result)

    @staticmethod
    def _representative_detection(
        mp_result: object,
        target: ExpressionLabel,
        inference_ms: float,
        fps: float,
        show_debug: bool,
        *,
        hold_ms: int = 500,
    ) -> DetectionResult:
        from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult

        if not isinstance(mp_result, MultiplayerDetectionResult):
            return DetectionResult.empty(timestamp=time.time(), target_expression=target)

        chosen = None
        for pr in mp_result.player_results:
            if pr.face_detected:
                chosen = pr
                break
        if chosen is None and mp_result.player_results:
            chosen = mp_result.player_results[0]

        if chosen is None:
            return DetectionResult.empty(
                timestamp=mp_result.timestamp,
                target_expression=target,
                processing_fps=fps,
                inference_time_ms=inference_ms,
            )

        hold_progress = min(1.0, chosen.hold_duration_ms / max(1, hold_ms))

        return DetectionResult(
            timestamp=mp_result.timestamp,
            face_detected=chosen.face_detected,
            face_count=mp_result.detected_face_count,
            tracking_status=TrackingStatus.TRACKING
            if chosen.face_detected
            else TrackingStatus.SEARCHING,
            bounding_box=chosen.bounding_box,
            detected_expression=chosen.detected_expression,
            expression_scores=dict(chosen.expression_scores),
            match_score=chosen.match_score,
            target_expression=chosen.target_expression or target,
            validation_status=chosen.validation_status,
            hold_duration_ms=chosen.hold_duration_ms,
            hold_progress=hold_progress,
            inference_time_ms=inference_ms,
            processing_fps=fps,
            is_stable=chosen.validation_status == ValidationStatus.CORRECT,
            debug={"multiplayer": True} if show_debug else {},
        )
