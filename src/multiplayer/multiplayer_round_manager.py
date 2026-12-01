"""Shared challenge sequence for all active multiplayer competitors."""

from __future__ import annotations

from src.core.enums import ExpressionLabel
from src.game.challenges import ChallengeGenerator
from src.multiplayer.multiplayer_game_config import MultiplayerGameConfig, round_duration_for_number


class MultiplayerRoundManager:
    """Advances one synchronized challenge list for the whole table."""

    def __init__(
        self,
        challenges: tuple[ExpressionLabel, ...],
        *,
        config: MultiplayerGameConfig,
    ) -> None:
        if not challenges:
            raise ValueError("challenge sequence cannot be empty")
        self._challenges = challenges
        self._config = config
        self._index = 0

    @classmethod
    def from_config(cls, config: MultiplayerGameConfig) -> MultiplayerRoundManager:
        generator = ChallengeGenerator(
            config.enabled_expressions,
            allow_consecutive_same_challenge=config.allow_consecutive_same_challenge,
            seed=config.challenge_seed,
        )
        challenges = generator.generate(config.difficulty.total_rounds)
        return cls(challenges, config=config)

    @property
    def total_rounds(self) -> int:
        return len(self._challenges)

    @property
    def current_round(self) -> int:
        return self._index + 1

    @property
    def current_challenge(self) -> ExpressionLabel:
        return self._challenges[self._index]

    @property
    def has_more_rounds(self) -> bool:
        return self._index < len(self._challenges) - 1

    def current_duration_seconds(self) -> float:
        return round_duration_for_number(self._config, self.current_round)

    def advance(self) -> bool:
        if self._index >= len(self._challenges) - 1:
            return False
        self._index += 1
        return True
