"""Balanced randomized facial-expression challenge sequences."""

from __future__ import annotations

import random
from collections.abc import Sequence

from src.core.enums import ExpressionLabel
from src.core.exceptions import ConfigurationError

_PLAYABLE_EXPRESSIONS = frozenset(
    {
        ExpressionLabel.SMILE,
        ExpressionLabel.SAD,
        ExpressionLabel.SCREAM,
        ExpressionLabel.ANGRY,
    }
)


class ChallengeGenerator:
    """Builds shuffled challenge lists with even expression distribution.

    When only one expression is enabled, every round repeats that expression and
    consecutive duplicates are allowed because no alternative exists.
    """

    def __init__(
        self,
        enabled_expressions: Sequence[ExpressionLabel],
        *,
        allow_consecutive_same_challenge: bool = False,
        seed: int | None = None,
    ) -> None:
        self._expressions = _validate_expressions(enabled_expressions)
        self._allow_consecutive = allow_consecutive_same_challenge
        self._rng = random.Random(seed)

    def generate(self, total_rounds: int) -> tuple[ExpressionLabel, ...]:
        if total_rounds <= 0:
            raise ConfigurationError("total_rounds must be positive")

        pool = _balanced_pool(self._expressions, total_rounds)
        self._rng.shuffle(pool)

        if len(self._expressions) == 1:
            return tuple(pool)

        if not self._allow_consecutive:
            pool = _break_consecutive_duplicates(pool, self._rng)

        return tuple(pool)


def _validate_expressions(
    expressions: Sequence[ExpressionLabel],
) -> tuple[ExpressionLabel, ...]:
    if not expressions:
        raise ConfigurationError("At least one expression must be enabled")

    validated: list[ExpressionLabel] = []
    for label in expressions:
        if label not in _PLAYABLE_EXPRESSIONS:
            raise ConfigurationError(f"Unsupported challenge expression: {label}")
        validated.append(label)

    return tuple(validated)


def _balanced_pool(
    expressions: tuple[ExpressionLabel, ...],
    total_rounds: int,
) -> list[ExpressionLabel]:
    count = len(expressions)
    base = total_rounds // count
    remainder = total_rounds % count

    pool: list[ExpressionLabel] = []
    for index, label in enumerate(expressions):
        repeats = base + (1 if index < remainder else 0)
        pool.extend([label] * repeats)
    return pool


def _has_consecutive_duplicates(sequence: Sequence[ExpressionLabel]) -> bool:
    return any(sequence[i] == sequence[i + 1] for i in range(len(sequence) - 1))


def _break_consecutive_duplicates(
    sequence: list[ExpressionLabel],
    rng: random.Random,
) -> list[ExpressionLabel]:
    """Reorder until no adjacent identical labels (when possible)."""
    result = list(sequence)
    if len(result) <= 1:
        return result

    attempts = 0
    while _has_consecutive_duplicates(result) and attempts < len(result) * 8:
        attempts += 1
        index = next(i for i in range(len(result) - 1) if result[i] == result[i + 1])
        duplicate = result[index]
        candidates = [
            pos
            for pos in range(len(result))
            if pos not in (index, index + 1) and result[pos] != duplicate
        ]
        if not candidates and index + 2 < len(result):
            swap_index = rng.randrange(index + 2, len(result))
            result[index + 1], result[swap_index] = result[swap_index], result[index + 1]
            continue
        if not candidates:
            break
        swap_index = rng.choice(candidates)
        result[index + 1], result[swap_index] = result[swap_index], result[index + 1]

    if _has_consecutive_duplicates(result):
        raise ConfigurationError(
            "Unable to build a challenge sequence without consecutive duplicates"
        )

    return result
