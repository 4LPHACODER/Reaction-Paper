"""Round and session scoring calculations."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.core.enums import RoundResultStatus

if TYPE_CHECKING:
    from config.settings import Settings


@dataclass(frozen=True)
class RoundScoreBreakdown:
    """Point components awarded for a single round."""

    base_score: int
    speed_bonus: int
    streak_bonus: int
    total_score: int


@dataclass
class ScoringSystem:
    """Tracks streaks and computes base, speed, and streak bonuses."""

    correct_score: int = 100
    incorrect_score: int = 0
    timeout_score: int = 0
    enable_speed_bonus: bool = True
    max_speed_bonus: int = 50
    enable_streak_bonus: bool = True
    streak_bonus_interval: int = 3
    streak_bonus_points: int = 25
    current_streak: int = 0
    longest_streak: int = 0

    @classmethod
    def from_settings(cls, settings: Settings) -> ScoringSystem:
        return cls(
            correct_score=_read_int(settings, "correct_score", 100),
            incorrect_score=_read_int(settings, "incorrect_score", 0),
            timeout_score=_read_int(settings, "timeout_score", 0),
            enable_speed_bonus=_read_bool(settings, "enable_speed_bonus", True),
            max_speed_bonus=_read_int(settings, "max_speed_bonus", 50),
            enable_streak_bonus=_read_bool(settings, "enable_streak_bonus", True),
            streak_bonus_interval=_read_int(settings, "streak_bonus_interval", 3),
            streak_bonus_points=_read_int(settings, "streak_bonus_points", 25),
        )

    def score_round(
        self,
        status: RoundResultStatus,
        *,
        remaining_seconds: float = 0.0,
        total_seconds: float,
    ) -> RoundScoreBreakdown:
        if status == RoundResultStatus.CORRECT:
            return self._score_correct(remaining_seconds, total_seconds)
        self.reset_streak()
        base = self.timeout_score if status == RoundResultStatus.TIMEOUT else self.incorrect_score
        return RoundScoreBreakdown(base, 0, 0, base)

    def _score_correct(self, remaining_seconds: float, total_seconds: float) -> RoundScoreBreakdown:
        base = self.correct_score
        speed_bonus = self._speed_bonus(remaining_seconds, total_seconds)

        self.current_streak += 1
        self.longest_streak = max(self.longest_streak, self.current_streak)

        streak_bonus = 0
        if (
            self.enable_streak_bonus
            and self.streak_bonus_interval > 0
            and self.current_streak % self.streak_bonus_interval == 0
        ):
            streak_bonus = self.streak_bonus_points

        total = base + speed_bonus + streak_bonus
        return RoundScoreBreakdown(base, speed_bonus, streak_bonus, total)

    def _speed_bonus(self, remaining_seconds: float, total_seconds: float) -> int:
        if not self.enable_speed_bonus or total_seconds <= 0:
            return 0
        raw = math.floor(self.max_speed_bonus * (remaining_seconds / total_seconds))
        return max(0, min(self.max_speed_bonus, raw))

    def reset_streak(self) -> None:
        self.current_streak = 0

    @staticmethod
    def success_rate_percent(correct: int, completed_rounds: int) -> float | None:
        if completed_rounds <= 0:
            return None
        return (correct / completed_rounds) * 100.0

    @staticmethod
    def average_reaction_time(success_times: list[float]) -> float | None:
        if not success_times:
            return None
        return sum(success_times) / len(success_times)


def _read_int(settings: object, attribute: str, default: int) -> int:
    value = getattr(settings, attribute, None)
    return default if value is None else int(value)


def _read_bool(settings: object, attribute: str, default: bool) -> bool:
    value = getattr(settings, attribute, None)
    return default if value is None else bool(value)
