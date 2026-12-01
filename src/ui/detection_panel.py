"""Expression testing and debug panel widgets."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.ai.detection_result import DetectionResult
from src.core.enums import ExpressionLabel, ValidationStatus


class DetectionPanel(QWidget):
    """Manual target selection and live validation readout."""

    target_changed = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._buttons: dict[ExpressionLabel, QPushButton] = {}
        self._score_bars: dict[str, QProgressBar] = {}
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(12)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(10)

        title = QLabel("Expression Testing")
        title.setObjectName("SectionTitle")
        card_layout.addWidget(title)

        hint = QLabel("Select a target gesture, then hold it steadily in front of the webcam.")
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        card_layout.addWidget(hint)

        button_row = QHBoxLayout()
        self._button_group = QButtonGroup(self)
        self._button_group.setExclusive(True)
        for label in (
            ExpressionLabel.SMILE,
            ExpressionLabel.SAD,
            ExpressionLabel.SCREAM,
            ExpressionLabel.ANGRY,
        ):
            button = QPushButton(label.value.title())
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, expr=label: self._on_target(expr))
            self._button_group.addButton(button)
            self._buttons[label] = button
            button_row.addWidget(button)
        card_layout.addLayout(button_row)
        self._buttons[ExpressionLabel.SMILE].setChecked(True)

        self.target_label = QLabel("Target: SMILE")
        self.detected_label = QLabel("Detected: NO_FACE")
        self.match_label = QLabel("Match Score: 0%")
        self.validation_label = QLabel("Validation: IDLE")
        for widget in (
            self.target_label,
            self.detected_label,
            self.match_label,
            self.validation_label,
        ):
            card_layout.addWidget(widget)

        hold_caption = QLabel("Hold Progress")
        hold_caption.setObjectName("Muted")
        card_layout.addWidget(hold_caption)
        self.hold_bar = QProgressBar()
        self.hold_bar.setRange(0, 100)
        self.hold_bar.setValue(0)
        card_layout.addWidget(self.hold_bar)

        scores_title = QLabel("Expression Scores")
        scores_title.setObjectName("SectionTitle")
        card_layout.addWidget(scores_title)

        score_grid = QGridLayout()
        for row, name in enumerate(("smile", "sad", "scream", "angry")):
            label = QLabel(name.title())
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(0)
            self._score_bars[name] = bar
            score_grid.addWidget(label, row, 0)
            score_grid.addWidget(bar, row, 1)
        card_layout.addLayout(score_grid)

        debug_title = QLabel("Debug")
        debug_title.setObjectName("SectionTitle")
        card_layout.addWidget(debug_title)
        self.debug_label = QLabel("Camera inactive")
        self.debug_label.setObjectName("Muted")
        self.debug_label.setWordWrap(True)
        card_layout.addWidget(self.debug_label)

        blend_title = QLabel("Top Blendshapes")
        blend_title.setObjectName("Muted")
        card_layout.addWidget(blend_title)
        self.blend_label = QLabel("-")
        self.blend_label.setObjectName("Muted")
        self.blend_label.setWordWrap(True)
        card_layout.addWidget(self.blend_label)

        hybrid_title = QLabel("Hybrid / Target-aware")
        hybrid_title.setObjectName("SectionTitle")
        card_layout.addWidget(hybrid_title)
        self.hybrid_label = QLabel("Hybrid AI inactive")
        self.hybrid_label.setObjectName("Muted")
        self.hybrid_label.setWordWrap(True)
        card_layout.addWidget(self.hybrid_label)

        card_layout.addStretch(1)
        root.addWidget(card)

    def _on_target(self, expression: ExpressionLabel) -> None:
        self.target_label.setText(f"Target: {expression.value.upper()}")
        self.target_changed.emit(expression)

    def current_target(self) -> ExpressionLabel:
        for label, button in self._buttons.items():
            if button.isChecked():
                return label
        return ExpressionLabel.SMILE

    def update_result(self, result: DetectionResult) -> None:
        self.detected_label.setText(f"Detected: {result.detected_expression.value.upper()}")
        self.match_label.setText(f"Match Score: {result.match_score * 100:.0f}%")
        self.validation_label.setText(f"Validation: {result.validation_status.value.upper()}")
        self.hold_bar.setValue(int(result.hold_progress * 100))

        status = result.validation_status
        if status == ValidationStatus.CORRECT:
            self.validation_label.setObjectName("StatusOk")
        elif status in {ValidationStatus.INCORRECT, ValidationStatus.NO_FACE}:
            self.validation_label.setObjectName("StatusError")
        elif status in {
            ValidationStatus.HOLDING,
            ValidationStatus.INSUFFICIENT_SCORE,
            ValidationStatus.AMBIGUOUS,
        }:
            self.validation_label.setObjectName("StatusWarn")
        else:
            self.validation_label.setObjectName("Muted")
        self.validation_label.style().unpolish(self.validation_label)
        self.validation_label.style().polish(self.validation_label)

        for name, bar in self._score_bars.items():
            bar.setValue(int(result.expression_scores.get(name, 0.0) * 100))

        camera = result.debug.get("camera", {}) if result.debug else {}
        self.debug_label.setText(
            " | ".join(
                [
                    f"Faces: {result.face_count}",
                    f"Tracking: {result.tracking_status.value}",
                    f"FPS: {result.processing_fps:.1f}",
                    f"AI: {result.inference_time_ms:.1f} ms",
                    f"Res: {camera.get('width', '-')}x{camera.get('height', '-')}",
                    f"Stable: {result.is_stable}",
                ]
            )
        )

        if result.blendshapes:
            top = sorted(result.blendshapes.items(), key=lambda item: item[1], reverse=True)[:8]
            self.blend_label.setText(", ".join(f"{name}={score:.2f}" for name, score in top) or "-")
        else:
            self.blend_label.setText("-")

        hybrid_lines: list[str] = []
        if result.debug:
            pattern = result.debug.get("sad_pattern")
            if pattern:
                hybrid_lines.append(f"Sad pattern: {pattern}")
            thresh = result.debug.get("target_match_threshold")
            if thresh is not None:
                hybrid_lines.append(f"Target match≥ {float(thresh):.2f}")
            reject = result.debug.get("reject_reason")
            if reject:
                hybrid_lines.append(f"Reject: {reject}")
            scores_dbg = result.debug.get("hybrid_scores")
            if isinstance(scores_dbg, dict):
                hybrid_lines.append(
                    "Scores: "
                    + ", ".join(f"{k}={float(v):.2f}" for k, v in sorted(scores_dbg.items()))
                )
        if hasattr(self, "hybrid_label"):
            self.hybrid_label.setText("\n".join(hybrid_lines) if hybrid_lines else "Hybrid AI inactive")
