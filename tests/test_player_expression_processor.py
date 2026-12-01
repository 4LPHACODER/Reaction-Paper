"""Tests for isolated per-player expression processors."""

from __future__ import annotations

from src.ai.detection_result import LandmarkPoint
from src.ai.face_observation import FaceObservation
from src.ai.player_expression_processor import PlayerExpressionProcessor
from src.core.enums import ExpressionLabel, ValidationStatus


def _processor() -> PlayerExpressionProcessor:
    return PlayerExpressionProcessor.from_thresholds(
        thresholds={
            ExpressionLabel.SMILE: 0.60,
            ExpressionLabel.SAD: 0.50,
            ExpressionLabel.SCREAM: 0.65,
            ExpressionLabel.ANGRY: 0.55,
        },
        enabled_expressions=(
            ExpressionLabel.SMILE,
            ExpressionLabel.SAD,
            ExpressionLabel.SCREAM,
            ExpressionLabel.ANGRY,
        ),
        smoothing_window=1,
        match_threshold=0.80,
        hold_ms=0,
    )


def _smile_obs() -> FaceObservation:
    return FaceObservation.from_landmarks(
        landmarks=(LandmarkPoint(0.2, 0.2), LandmarkPoint(0.4, 0.4)),
        blendshapes={
            "mouthSmileLeft": 0.95,
            "mouthSmileRight": 0.95,
            "cheekSquintLeft": 0.5,
            "cheekSquintRight": 0.5,
        },
        frame_id=1,
        timestamp=0.0,
    )


def _sad_obs() -> FaceObservation:
    return FaceObservation.from_landmarks(
        landmarks=(LandmarkPoint(0.2, 0.2), LandmarkPoint(0.4, 0.4)),
        blendshapes={
            "mouthFrownLeft": 0.9,
            "mouthFrownRight": 0.9,
            "browInnerUp": 0.8,
        },
        frame_id=1,
        timestamp=0.0,
    )


def test_processors_do_not_share_classifier_state() -> None:
    a = _processor()
    b = _processor()
    a.set_target(ExpressionLabel.SMILE)
    b.set_target(ExpressionLabel.SAD)
    out_a = a.process(_smile_obs(), ExpressionLabel.SMILE, tracking_ok=True, timestamp=0.0)
    out_b = b.process(_sad_obs(), ExpressionLabel.SAD, tracking_ok=True, timestamp=0.0)
    assert out_a.detected_expression == ExpressionLabel.SMILE
    assert out_b.detected_expression == ExpressionLabel.SAD


def test_reset_on_lost_tracking() -> None:
    proc = _processor()
    proc.set_target(ExpressionLabel.SMILE)
    proc.process(_smile_obs(), ExpressionLabel.SMILE, tracking_ok=True, timestamp=0.0)
    lost = proc.process(None, ExpressionLabel.SMILE, tracking_ok=False, timestamp=0.1)
    assert lost.validation_status == ValidationStatus.NO_FACE
    recovered = proc.process(_smile_obs(), ExpressionLabel.SMILE, tracking_ok=True, timestamp=0.2)
    assert recovered.detected_expression == ExpressionLabel.SMILE
