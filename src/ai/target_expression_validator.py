"""Target-aware expression validation (v1.1): score-first acceptance with conflict gating."""

from __future__ import annotations

import time
from collections.abc import Mapping

from src.ai.gesture_validator import GestureValidator, ValidationOutcome
from src.core.enums import ExpressionLabel, ValidationStatus

# Gameplay may accept the target without ``detected == target`` when target
# evidence is strong, conflicts are low, and (for sad) a hybrid pattern is present.


class TargetExpressionValidator(GestureValidator):
    """Expression-specific match thresholds with target-score-first acceptance."""

    def __init__(
        self,
        *,
        expression_match_thresholds: Mapping[ExpressionLabel, float],
        hold_ms: int = 500,
        conflict_margin: float = 0.08,
        strong_target_delta: float = 0.12,
        legacy_match_threshold: float = 0.80,
        enabled: bool = True,
    ) -> None:
        super().__init__(match_threshold=legacy_match_threshold, hold_ms=hold_ms)
        self.legacy_match_threshold = float(legacy_match_threshold)
        self.expression_match_thresholds = dict(expression_match_thresholds)
        self.conflict_margin = conflict_margin
        self.strong_target_delta = strong_target_delta
        self.target_aware_enabled = enabled

    def match_threshold_for(self, target: ExpressionLabel | None) -> float:
        if target is None:
            return self.match_threshold
        return float(
            self.expression_match_thresholds.get(target, self.match_threshold)
        )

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
        target_score: float | None = None,
        expression_scores: Mapping[str, float] | None = None,
        sad_pattern: str = "none",
        pattern_flags: Mapping[str, bool] | None = None,
    ) -> ValidationOutcome:
        detected_label = detected
        if not self.target_aware_enabled:
            outcome = super().validate(
                detected=detected,
                match_score=match_score,
                face_detected=face_detected,
                face_count=face_count,
                allow_multiple_faces=allow_multiple_faces,
                is_ambiguous=is_ambiguous,
                now=now,
            )
            return outcome

        current = now if now is not None else time.monotonic()
        scores = dict(expression_scores or {})
        effective_target_score = (
            float(target_score) if target_score is not None else float(match_score)
        )

        if self._target is None:
            self.reset_hold()
            return ValidationOutcome(
                status=ValidationStatus.IDLE,
                hold_duration_ms=0.0,
                hold_progress=0.0,
                is_stable=False,
                match_score=effective_target_score,
                reject_reason="no_target",
            )

        if not face_detected or detected == ExpressionLabel.NO_FACE or face_count <= 0:
            self.reset_hold()
            return ValidationOutcome(
                status=ValidationStatus.NO_FACE,
                hold_duration_ms=0.0,
                hold_progress=0.0,
                is_stable=False,
                match_score=0.0,
                reject_reason="no_face",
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
                match_score=effective_target_score,
                reject_reason="multiple_faces",
            )

        threshold = self.match_threshold_for(self._target)
        target_key = self._target.value
        top_conflict = self._max_conflict_score(scores, target_key)

        if (
            is_ambiguous
            and detected == ExpressionLabel.UNKNOWN
            and not self._target_evidence_ok(
                target=self._target,
                target_score=effective_target_score,
                threshold=threshold,
                top_conflict=top_conflict,
                sad_pattern=sad_pattern,
                pattern_flags=pattern_flags,
                detected=detected_label,
            )
        ):
                self.reset_hold()
                return ValidationOutcome(
                    status=ValidationStatus.AMBIGUOUS,
                    hold_duration_ms=0.0,
                    hold_progress=0.0,
                    is_stable=False,
                    match_score=effective_target_score,
                    reject_reason="ambiguous",
                )

        if not self._target_evidence_ok(
            target=self._target,
            target_score=effective_target_score,
            threshold=threshold,
            top_conflict=top_conflict,
            sad_pattern=sad_pattern,
            pattern_flags=pattern_flags,
            detected=detected_label,
        ):
            self.reset_hold()
            reason = "insufficient_target_score"
            if top_conflict >= effective_target_score - self.conflict_margin:
                reason = "conflict"
            elif self._target == ExpressionLabel.SAD and not self._sad_pattern_ok(
                sad_pattern, pattern_flags
            ):
                reason = "sad_pattern_missing"
            elif effective_target_score < threshold:
                reason = "insufficient_target_score"
            return ValidationOutcome(
                status=ValidationStatus.INSUFFICIENT_SCORE,
                hold_duration_ms=0.0,
                hold_progress=0.0,
                is_stable=False,
                match_score=effective_target_score,
                reject_reason=reason,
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
            match_score=effective_target_score,
            reject_reason=None,
        )

    def _max_conflict_score(self, scores: Mapping[str, float], target_key: str) -> float:
        conflict = 0.0
        for key, value in scores.items():
            if key == target_key:
                continue
            conflict = max(conflict, float(value))
        return conflict

    def _sad_pattern_ok(self, sad_pattern: str, pattern_flags: Mapping[str, bool] | None) -> bool:
        if sad_pattern in {"A", "B", "C"}:
            return True
        if pattern_flags:
            return any(pattern_flags.values())
        return False

    def _target_evidence_ok(
        self,
        *,
        target: ExpressionLabel,
        target_score: float,
        threshold: float,
        top_conflict: float,
        sad_pattern: str,
        pattern_flags: Mapping[str, bool] | None,
        detected: ExpressionLabel,
    ) -> bool:
        if target_score < threshold:
            return False
        if top_conflict >= target_score - self.conflict_margin:
            return False

        strong = target_score >= threshold + self.strong_target_delta
        if target == ExpressionLabel.SAD:
            return (
                self._sad_pattern_ok(sad_pattern, pattern_flags)
                or detected == ExpressionLabel.SAD
                or strong
            )
        return True