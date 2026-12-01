"""Player identity and runtime statistics."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from src.core.exceptions import PlayerNameError

_MAX_NAME_LENGTH = 30
_FORBIDDEN_NAME_SUBSTRINGS = ("/", "\\", "..")


@dataclass
class Player:
    """In-memory player record for a single gameplay session."""

    player_id: UUID
    player_name: str
    total_score: int = 0
    correct_reactions: int = 0
    incorrect_reactions: int = 0
    timeouts: int = 0
    current_streak: int = 0
    longest_streak: int = 0
    total_reaction_time: float = 0.0
    average_reaction_time: float | None = None
    session_id: UUID | None = None

    @classmethod
    def create(cls, player_name: str, *, session_id: UUID | None = None) -> Player:
        normalized = validate_player_name(player_name)
        return cls(
            player_id=uuid4(),
            player_name=normalized,
            session_id=session_id,
        )


def validate_player_name(name: str) -> str:
    """Return a normalized player name or raise ``PlayerNameError``."""
    trimmed = name.strip()
    if not trimmed:
        raise PlayerNameError("Player name cannot be empty")
    if len(trimmed) > _MAX_NAME_LENGTH:
        raise PlayerNameError(f"Player name must be at most {_MAX_NAME_LENGTH} characters")
    for fragment in _FORBIDDEN_NAME_SUBSTRINGS:
        if fragment in trimmed:
            raise PlayerNameError("Player name contains forbidden path-like characters")
    return trimmed
