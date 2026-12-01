"""Validation and round outcome feedback strip."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from src.ai.detection_result import DetectionResult
from src.core.enums import ExpressionLabel, GameState, ValidationStatus

_STATUS_COPY: dict[ValidationStatus, tuple[str, str]] = {
    ValidationStatus.IDLE: ("Get ready…", "FeedbackStatus"),
    ValidationStatus.HOLDING: ("Hold steady…", "FeedbackHolding"),
    ValidationStatus.CORRECT: ("Perfect!", "FeedbackCorrect"),
    ValidationStatus.INCORRECT: ("Wrong expression — try again!", "FeedbackWrong"),
    ValidationStatus.NO_FACE: ("Face not found — center yourself", "FeedbackWrong"),
    ValidationStatus.MULTIPLE_FACES: ("One face only — stay centered", "FeedbackNeutral"),
    ValidationStatus.INSUFFICIENT_SCORE: ("Push the expression harder", "FeedbackHolding"),
    ValidationStatus.AMBIGUOUS: ("Too mixed — lean into the target", "FeedbackNeutral"),
    ValidationStatus.UNSTABLE: ("Hold still…", "FeedbackNeutral"),
}

_HARD_STATUS_COPY: dict[ValidationStatus, tuple[str, str]] = {
    ValidationStatus.IDLE: ("Ready", "FeedbackStatus"),
    ValidationStatus.HOLDING: ("Hold!", "FeedbackHolding"),
    ValidationStatus.CORRECT: ("Hit!", "FeedbackCorrect"),
    ValidationStatus.INCORRECT: ("Wrong", "FeedbackWrong"),
    ValidationStatus.NO_FACE: ("No face", "FeedbackWrong"),
    ValidationStatus.MULTIPLE_FACES: ("One face", "FeedbackNeutral"),
    ValidationStatus.INSUFFICIENT_SCORE: ("Bigger!", "FeedbackHolding"),
    ValidationStatus.AMBIGUOUS: ("Clearer", "FeedbackNeutral"),
    ValidationStatus.UNSTABLE: ("Steady", "FeedbackNeutral"),
}

_COACHING: dict[ExpressionLabel, str] = {
    ExpressionLabel.SMILE: "Smile wider — lift the cheeks",
    ExpressionLabel.SAD: "Drop the corners — soft frown",
    ExpressionLabel.ANGRY: "Brows down — press lips",
    ExpressionLabel.SCREAM: "Jaw open — eyes wide",
    ExpressionLabel.NEUTRAL: "Relax face — soft jaw",
}

_HARD_COACHING: dict[ExpressionLabel, str] = {
    ExpressionLabel.SMILE: "Smile up",
    ExpressionLabel.SAD: "Frown down",
    ExpressionLabel.ANGRY: "Brows + press",
    ExpressionLabel.SCREAM: "Jaw open",
    ExpressionLabel.NEUTRAL: "Relax",
}


class ReactionFeedback(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ReactionFeedback")
        self._compact = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        self.status_label = QLabel("Hold your neutral face…")
        self.status_label.setObjectName("FeedbackStatus")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        self.status_label.setMinimumHeight(36)
        layout.addWidget(self.status_label)

    def set_compact(self, compact: bool) -> None:
        """Hard mode: short coaching lines; Easy/Normal keep longer copy."""
        self._compact = bool(compact)

    def update_from_detection(
        self,
        result: DetectionResult | None,
        *,
        validation_armed: bool,
        incorrect_feedback: bool,
    ) -> None:
        if result is None:
            self._set("Align your face in the frame", "FeedbackStatus")
            return
        if not validation_armed:
            self._set(
                "Neutral…" if self._compact else "Relax to neutral before the round counts…",
                "FeedbackNeutral",
            )
            return
        if incorrect_feedback or result.validation_status == ValidationStatus.INCORRECT:
            self._set(self._coach_for(result.target_expression, wrong=True), "FeedbackWrong")
            return
        status = result.validation_status
        if status == ValidationStatus.HOLDING:
            progress = int(result.hold_progress * 100)
            if self._compact:
                self._set(f"Hold {progress}%", "FeedbackHolding")
            else:
                self._set(f"Hold steady… {progress}%", "FeedbackHolding")
            return
        if status in (
            ValidationStatus.INSUFFICIENT_SCORE,
            ValidationStatus.AMBIGUOUS,
            ValidationStatus.UNSTABLE,
        ):
            self._set(self._coach_for(result.target_expression), "FeedbackHolding")
            return
        copy = _HARD_STATUS_COPY if self._compact else _STATUS_COPY
        text, name = copy.get(status, ("Keep going…", "FeedbackStatus"))
        self._set(text, name)

    def set_round_outcome(self, state: GameState) -> None:
        if state == GameState.ROUND_SUCCESS:
            text, name = ("Hit!" if self._compact else "Round complete!", "FeedbackCorrect")
        elif state == GameState.ROUND_FAILED:
            text, name = ("Miss" if self._compact else "Time's up!", "FeedbackWrong")
        elif state == GameState.ROUND_TRANSITION:
            text, name = ("Next…" if self._compact else "Next round…", "FeedbackStatus")
        else:
            return
        if self.status_label.text() == text and self.status_label.objectName() == name:
            return
        self._set(text, name)

    def _coach_for(self, target: ExpressionLabel | None, *, wrong: bool = False) -> str:
        table = _HARD_COACHING if self._compact else _COACHING
        tip = table.get(target or ExpressionLabel.NEUTRAL, "Try again")
        if wrong:
            return f"Wrong — {tip}" if not self._compact else f"No — {tip}"
        return tip

    def _set(self, text: str, object_name: str) -> None:
        if self.status_label.text() == text and self.status_label.objectName() == object_name:
            return
        self.status_label.setText(text)
        self.status_label.setObjectName(object_name)
        self._repolish()

    def _repolish(self) -> None:
        style = self.status_label.style()
        if style is None:
            return
        style.unpolish(self.status_label)
        style.polish(self.status_label)
