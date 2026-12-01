"""Isolated expression classification and validation for one player slot."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from config.settings import Settings
from src.ai.expression_classifier import ExpressionClassifier
from src.ai.expression_runtime import build_classifier, build_validator
from src.ai.face_observation import FaceObservation
from src.ai.gesture_validator import GestureValidator
from src.ai.hybrid_expression_classifier import HybridExpressionClassifier
from src.ai.landmark_geometry import extract_geometry_features
from src.ai.target_expression_validator import TargetExpressionValidator
from src.core.enums import ExpressionLabel, ValidationStatus


@dataclass
class PlayerExpressionOutcome:
    """Classification + validation snapshot for one slot."""

    detected_expression: ExpressionLabel
    expression_scores: dict[str, float]
    match_score: float
    validation_status: ValidationStatus
    hold_duration_ms: float
    hold_progress: float
    is_ambiguous: bool = False
    reject_reason: str | None = None
    sad_pattern: str = "none"


@dataclass
class PlayerExpressionProcessor:
    """Per-slot classifier and validator (multi-face safe)."""

    classifier: ExpressionClassifier | HybridExpressionClassifier
    validator: GestureValidator | TargetExpressionValidator
    _use_hybrid: bool = False
    _use_target_aware: bool = False
    _last_tracking_ok: bool = field(default=True, init=False, repr=False)

    @classmethod
    def from_settings(cls, settings: Settings) -> PlayerExpressionProcessor:
        classifier = build_classifier(settings)
        validator = build_validator(settings)
        return cls(
            classifier=classifier,
            validator=validator,
            _use_hybrid=settings.enable_hybrid_expression_classifier,
            _use_target_aware=settings.enable_target_aware_validation,
        )

    @classmethod
    def from_thresholds(
        cls,
        *,
        thresholds: dict[ExpressionLabel, float],
        enabled_expressions: tuple[ExpressionLabel, ...],
        smoothing_window: int,
        match_threshold: float,
        hold_ms: int,
        enable_hysteresis: bool = False,
        hysteresis_exit_delta: float = 0.05,
        settings: Settings | None = None,
    ) -> PlayerExpressionProcessor:
        if settings is not None:
            processor = cls.from_settings(settings)
            processor.classifier.thresholds.update(thresholds)
            if isinstance(processor.validator, TargetExpressionValidator):
                processor.validator.expression_match_thresholds.update(thresholds)
            else:
                processor.validator.match_threshold = match_threshold
            processor.validator.hold_ms = hold_ms
            return processor

        classifier = ExpressionClassifier(
            thresholds,
            enabled_expressions=enabled_expressions,
            smoothing_window=smoothing_window,
            enable_hysteresis=enable_hysteresis,
            hysteresis_exit_delta=hysteresis_exit_delta,
        )
        validator = GestureValidator(match_threshold=match_threshold, hold_ms=hold_ms)
        return cls(classifier=classifier, validator=validator)

    def set_neutral_baseline(self, baseline: Mapping[str, float] | None) -> None:
        if isinstance(self.classifier, HybridExpressionClassifier):
            self.classifier.set_neutral_baseline(baseline)

    def set_target(self, expression: ExpressionLabel | None) -> None:
        self.validator.set_target(expression)

    def reset(self) -> None:
        self.classifier.reset()
        self.validator.reset()
        self._last_tracking_ok = True

    def process(
        self,
        observation: FaceObservation | None,
        target: ExpressionLabel | None,
        *,
        tracking_ok: bool,
        timestamp: float | None = None,
    ) -> PlayerExpressionOutcome:
        if target is not None and self.validator.target_expression != target:
            self.validator.set_target(target)

        if not tracking_ok:
            if self._last_tracking_ok:
                self.validator.reset_hold()
                self.classifier.reset()
            self._last_tracking_ok = False
            return PlayerExpressionOutcome(
                detected_expression=ExpressionLabel.NO_FACE,
                expression_scores={},
                match_score=0.0,
                validation_status=ValidationStatus.NO_FACE,
                hold_duration_ms=0.0,
                hold_progress=0.0,
            )

        self._last_tracking_ok = True
        face_count = 1 if observation is not None else 0
        blendshapes = observation.blendshapes if observation is not None else None
        landmarks: Sequence[Any] | None = observation.landmarks if observation is not None else None

        sad_pattern = "none"
        pattern_flags: dict[str, bool] = {}

        if self._use_hybrid and isinstance(self.classifier, HybridExpressionClassifier):
            hybrid = self.classifier.classify(
                blendshapes,
                face_count=face_count,
                allow_multiple_faces=True,
                landmarks=landmarks,
                geometry=extract_geometry_features(landmarks),
            )
            classification = hybrid.as_classification_outcome()
            sad_pattern = hybrid.sad_pattern
            pattern_flags = dict(hybrid.pattern_flags)
            scores = hybrid.scores
            detected = hybrid.label
            is_ambiguous = hybrid.is_ambiguous
        else:
            classification = self.classifier.classify(
                blendshapes,
                face_count=face_count,
                allow_multiple_faces=True,
            )
            scores = classification.scores
            detected = classification.label
            is_ambiguous = classification.is_ambiguous

        target_label = target or self.validator.target_expression
        target_score = scores.get(target_label.value, 0.0) if target_label else classification.match_score

        if self._use_target_aware and isinstance(self.validator, TargetExpressionValidator):
            validation = self.validator.validate(
                detected=detected,
                match_score=classification.match_score,
                target_score=target_score,
                expression_scores=scores,
                face_detected=observation is not None,
                face_count=face_count,
                allow_multiple_faces=True,
                is_ambiguous=is_ambiguous,
                now=timestamp,
                sad_pattern=sad_pattern,
                pattern_flags=pattern_flags,
            )
        else:
            validation = self.validator.validate(
                detected=classification.label,
                match_score=target_score,
                face_detected=observation is not None,
                face_count=face_count,
                allow_multiple_faces=True,
                is_ambiguous=classification.is_ambiguous,
                now=timestamp,
            )
        return PlayerExpressionOutcome(
            detected_expression=detected,
            expression_scores=dict(scores),
            match_score=target_score,
            validation_status=validation.status,
            hold_duration_ms=validation.hold_duration_ms,
            hold_progress=validation.hold_progress,
            is_ambiguous=is_ambiguous,
            reject_reason=validation.reject_reason,
            sad_pattern=sad_pattern,
        )