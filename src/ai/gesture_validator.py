"""Validate a selected target expression against live classifications."""

from __future__ import annotations

import time
from dataclasses import dataclass

from src.core.enums import ExpressionLabel, ValidationStatus


@dataclass(frozen=True)
class ValidationOutcome:
    """Validation state for the current target expression."""

    status: ValidationStatus
    hold_duration_ms: float
    hold_progress: float
    is_stable: bool
    match_score: float
    reject_reason: str | None = None


class GestureValidator:
    """Require sustained correct expression matching before acceptance."""

    def __init__(
        self,
        *,
        match_threshold: float = 0.80,
        hold_ms: int = 500,
    ) -> None:
        self.match_threshold = match_threshold
        self.hold_ms = max(0, int(hold_ms))
        self._target: ExpressionLabel | None = None
        self._hold_started_at: float | None = None
        self._last_status = ValidationStatus.IDLE

    @property
    def target_expression(self) -> ExpressionLabel | None:
        return self._target

    def set_target(self, expression: ExpressionLabel | None) -> None:
        if expression != self._target:
            self._target = expression
            self.reset_hold()

    def reset(self) -> None:
        self._target = None
        self.reset_hold()
        self._last_status = ValidationStatus.IDLE

    def reset_hold(self) -> None:
        self._hold_started_at = None

    def validate(
        self,
        *,
        detected: ExpressionLabel,
        match_score: float,
        face_detected: bool,
        face_count: int = 1,
        allow_multiple_faces: bool = False,
        is_ambiguous: bool = False,
        now: float | None = None,
    ) -> ValidationOutcome:
        current = now if now is not None else time.monotonic()

        if self._target is None:
            self.reset_hold()
            return ValidationOutcome(
                status=ValidationStatus.IDLE,
                hold_duration_ms=0.0,
                hold_progress=0.0,
                is_stable=False,
                match_score=match_score,
            )

        if not face_detected or detected == ExpressionLabel.NO_FACE or face_count <= 0:
            self.reset_hold()
            return ValidationOutcome(
                status=ValidationStatus.NO_FACE,
                hold_duration_ms=0.0,
                hold_progress=0.0,
                is_stable=False,
                match_score=0.0,
            )

        if (face_count > 1 and not allow_multiple_faces) or (
            detected == ExpressionLabel.MULTIPLE_FACES and not allow_multiple_faces
        ):
            self.reset_hold()
            return ValidationOutcome(
                status=ValidationStatus.MULTIPLE_FACES,
                hold_duration_ms=0.0,
                hold_progress=0.0,
                is_stable=False,
                match_score=match_score,
            )

        if is_ambiguous or detected == ExpressionLabel.UNKNOWN:
            self.reset_hold()
            return ValidationOutcome(
                status=ValidationStatus.AMBIGUOUS,
                hold_duration_ms=0.0,
                hold_progress=0.0,
                is_stable=False,
                match_score=match_score,
            )

        if detected != self._target:
            self.reset_hold()
            return ValidationOutcome(
                status=ValidationStatus.INCORRECT,
                hold_duration_ms=0.0,
                hold_progress=0.0,
                is_stable=False,
                match_score=match_score,
            )

        if match_score < self.match_threshold:
            self.reset_hold()
            return ValidationOutcome(
                status=ValidationStatus.INSUFFICIENT_SCORE,
                hold_duration_ms=0.0,
                hold_progress=0.0,
                is_stable=False,
                match_score=match_score,
            )

        if self._hold_started_at is None:
            self._hold_started_at = current

        hold_duration_ms = max(0.0, (current - self._hold_started_at) * 1000.0)
        if self.hold_ms <= 0:
            progress = 1.0
            status = ValidationStatus.CORRECT
            is_stable = True
        else:
            progress = min(1.0, hold_duration_ms / float(self.hold_ms))
            if hold_duration_ms >= self.hold_ms:
                status = ValidationStatus.CORRECT
                is_stable = True
            else:
                status = ValidationStatus.HOLDING
                is_stable = False

        self._last_status = status
        return ValidationOutcome(
            status=status,
            hold_duration_ms=hold_duration_ms,
            hold_progress=progress,
            is_stable=is_stable,
            match_score=match_score,
        )
