"""Unit tests for challenge generation."""

from __future__ import annotations

from collections import Counter

import pytest

from src.core.enums import ExpressionLabel
from src.core.exceptions import ConfigurationError
from src.game.challenges import ChallengeGenerator

_ALL = (
    ExpressionLabel.SMILE,
    ExpressionLabel.SAD,
    ExpressionLabel.SCREAM,
    ExpressionLabel.ANGRY,
)


@pytest.mark.parametrize(("rounds", "expected_each"), [(4, 1), (8, 2), (12, 3)])
def test_balanced_default_difficulties(rounds: int, expected_each: int) -> None:
    generator = ChallengeGenerator(_ALL, seed=7)
    sequence = generator.generate(rounds)
    assert len(sequence) == rounds
    counts = Counter(sequence)
    assert counts == Counter({label: expected_each for label in _ALL})


def test_reproducible_with_seed() -> None:
    first = ChallengeGenerator(_ALL, seed=99).generate(8)
    second = ChallengeGenerator(_ALL, seed=99).generate(8)
    assert first == second


def test_no_consecutive_duplicates_by_default() -> None:
    generator = ChallengeGenerator(_ALL, seed=42)
    sequence = generator.generate(12)
    assert all(sequence[index] != sequence[index + 1] for index in range(len(sequence) - 1))


def test_single_expression_allows_consecutive_and_repeats() -> None:
    generator = ChallengeGenerator((ExpressionLabel.SMILE,), seed=1)
    sequence = generator.generate(4)
    assert sequence == (
        ExpressionLabel.SMILE,
        ExpressionLabel.SMILE,
        ExpressionLabel.SMILE,
        ExpressionLabel.SMILE,
    )


def test_custom_round_count_even_distribution() -> None:
    generator = ChallengeGenerator(_ALL, seed=5)
    sequence = generator.generate(10)
    counts = Counter(sequence)
    assert len(sequence) == 10
    assert all(value in (2, 3) for value in counts.values())


def test_invalid_expression_rejected() -> None:
    with pytest.raises(ConfigurationError):
        ChallengeGenerator((ExpressionLabel.NEUTRAL,), seed=1).generate(4)


def test_empty_expression_list_rejected() -> None:
    with pytest.raises(ConfigurationError):
        ChallengeGenerator((), seed=1).generate(4)
