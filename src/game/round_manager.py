"""Round index tracking over a fixed challenge sequence."""

from __future__ import annotations

from dataclasses import dataclass

from src.core.enums import ExpressionLabel


@dataclass
class RoundManager:
    """Tracks which challenge is active within a session."""

    challenges: tuple[ExpressionLabel, ...]

    _index: int = 0

    @property
    def total_rounds(self) -> int:
        return len(self.challenges)

    @property
    def current_round(self) -> int:
        """One-based round number for display."""
        return self._index + 1

    @property
    def current_index(self) -> int:
        """Zero-based index into ``challenges``."""
        return self._index

    @property
    def current_challenge(self) -> ExpressionLabel:
        return self.challenges[self._index]

    def has_more_rounds(self) -> bool:
        return self._index < len(self.challenges)

    def advance(self) -> bool:
        """Move to the next round; returns False when the sequence is finished."""
        if self._index + 1 >= len(self.challenges):
            return False
        self._index += 1
        return True

    def reset(self) -> None:
        self._index = 0
