"""Current round challenge presentation (wide strip or compact card)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.core.enums import ExpressionLabel
from src.ui.design_system.icon_manager import expression_path

try:
    from PySide6.QtSvgWidgets import QSvgWidget
except ImportError:  # pragma: no cover
    QSvgWidget = None  # type: ignore[misc, assignment]

_EXPRESSION_EMOJI: dict[ExpressionLabel, str] = {
    ExpressionLabel.SMILE: "😊",
    ExpressionLabel.SAD: "😢",
    ExpressionLabel.SCREAM: "😱",
    ExpressionLabel.ANGRY: "😠",
    ExpressionLabel.NEUTRAL: "😐",
}

_INSTRUCTIONS: dict[ExpressionLabel, str] = {
    ExpressionLabel.SMILE: "Smile — lift cheeks and eyes",
    ExpressionLabel.SAD: "Frown — soft corners, brows up",
    ExpressionLabel.SCREAM: "Scream — jaw open, eyes wide",
    ExpressionLabel.ANGRY: "Anger — brows down, press lips",
    ExpressionLabel.NEUTRAL: "Neutral — relax the face",
}


class ChallengeCard(QFrame):
    def __init__(self, parent: QWidget | None = None, *, strip: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("ChallengeStrip" if strip else "ChallengeCard")
        self._strip = strip
        self._current_path: Path | None = None

        if strip:
            layout = QHBoxLayout(self)
            layout.setSpacing(18)
            layout.setContentsMargins(16, 12, 16, 12)

            self._svg: QSvgWidget | None = None
            if QSvgWidget is not None:
                self._svg = QSvgWidget(self)
                self._svg.setFixedSize(96, 96)
                self._svg.hide()
                layout.addWidget(self._svg, alignment=Qt.AlignmentFlag.AlignVCenter)

            self.emoji_label = QLabel("—")
            self.emoji_label.setObjectName("ChallengeEmoji")
            self.emoji_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.emoji_label.setFixedWidth(96)
            layout.addWidget(self.emoji_label)

            text_col = QVBoxLayout()
            text_col.setSpacing(4)
            hint = QLabel("Make this face")
            hint.setObjectName("Muted")
            text_col.addWidget(hint)
            self.name_label = QLabel("Waiting…")
            self.name_label.setObjectName("ChallengeName")
            text_col.addWidget(self.name_label)
            self.instruction_label = QLabel("")
            self.instruction_label.setObjectName("ChallengeInstruction")
            self.instruction_label.setWordWrap(True)
            text_col.addWidget(self.instruction_label)
            layout.addLayout(text_col, stretch=1)
            layout.addStretch(1)
        else:
            layout = QVBoxLayout(self)
            layout.setSpacing(8)
            layout.setContentsMargins(10, 10, 10, 10)
            hint = QLabel("Make this face")
            hint.setObjectName("Muted")
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(hint)

            self._svg = None
            if QSvgWidget is not None:
                self._svg = QSvgWidget(self)
                self._svg.setFixedSize(80, 80)
                self._svg.hide()
                layout.addWidget(self._svg, alignment=Qt.AlignmentFlag.AlignCenter)

            self.emoji_label = QLabel("—")
            self.emoji_label.setObjectName("ChallengeEmoji")
            self.emoji_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(self.emoji_label)

            self.name_label = QLabel("Waiting…")
            self.name_label.setObjectName("ChallengeName")
            self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(self.name_label)
            self.instruction_label = QLabel("")
            self.instruction_label.setObjectName("ChallengeInstruction")
            self.instruction_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.instruction_label.setWordWrap(True)
            layout.addWidget(self.instruction_label)

    def expression_asset_path(self) -> Path | None:
        """Resolved SVG path for the current challenge expression, if any."""
        return self._current_path

    def set_expression(self, expression: ExpressionLabel | None) -> None:
        if expression is None:
            self._current_path = None
            self._show_emoji("—")
            self.name_label.setText("Waiting…")
            self.instruction_label.setText("")
            self._apply_accent(None)
            return

        self.name_label.setText(expression.value.upper())
        self.instruction_label.setText(_INSTRUCTIONS.get(expression, "Match the expression"))
        self._apply_accent(expression)

        try:
            path = expression_path(expression)
        except KeyError:
            path = None
        self._current_path = path
        if path is not None and path.is_file() and self._svg is not None:
            self._svg.load(str(path))
            self._svg.show()
            self.emoji_label.hide()
            return

        self._current_path = None
        self._show_emoji(_EXPRESSION_EMOJI.get(expression, "❓"))

    def _show_emoji(self, text: str) -> None:
        if self._svg is not None:
            self._svg.hide()
        self.emoji_label.show()
        self.emoji_label.setText(text)

    def _apply_accent(self, expression: ExpressionLabel | None) -> None:
        accent = expression.value if expression is not None else ""
        self.setProperty("expressionAccent", accent)
        style = self.style()
        if style is not None:
            style.unpolish(self)
            style.polish(self)
        self.update()
