"""Active single-player session metadata."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.game.difficulty import DifficultyConfig
from src.game.player import Player


@dataclass
class GameSession:
    """Metadata for one single-player run."""

    session_id: UUID
    player: Player
    difficulty: DifficultyConfig
    consent: bool
    game_mode: str = "single_player"
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def create(
        cls,
        player: Player,
        difficulty: DifficultyConfig,
        *,
        consent: bool,
        session_id: UUID | None = None,
        game_mode: str = "single_player",
    ) -> GameSession:
        sid = session_id or uuid4()
        player.session_id = sid
        return cls(
            session_id=sid,
            player=player,
            difficulty=difficulty,
            consent=consent,
            game_mode=game_mode,
        )
