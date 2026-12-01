"""Lightweight Phase 5 multiplayer UI tests (no webcam)."""

from __future__ import annotations

from src.core.enums import DifficultyLevel
from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode
from src.ui.multiplayer_setup_screen import MultiplayerPlayerSetup, MultiplayerSetupPayload


def test_multiplayer_setup_payload_fields() -> None:
    payload = MultiplayerSetupPayload(
        players=[
            MultiplayerPlayerSetup("Alice", capture_consent=True, group_photo_consent=False),
            MultiplayerPlayerSetup("Bob", capture_consent=False, group_photo_consent=True),
        ],
        mode=MultiplayerCompetitionMode.SURVIVAL,
        difficulty=DifficultyLevel.HARD,
    )
    assert payload.mode == MultiplayerCompetitionMode.SURVIVAL
    assert payload.difficulty == DifficultyLevel.HARD
    assert payload.registrations == [("Alice", True), ("Bob", False)]
    assert payload.players[1].group_photo_consent is True


def test_multiplayer_scoreboard_import() -> None:
    from src.ui.components.multiplayer_scoreboard import MultiplayerScoreboard

    assert MultiplayerScoreboard is not None


def test_configure_match_reuses_session_player_ids() -> None:
    from uuid import uuid4

    from tests.test_multiplayer_game_engine import _engine

    sid = uuid4()
    p1, p2 = uuid4(), uuid4()
    engine, _clock = _engine(rounds=1)
    engine.start_match_setup()
    engine.configure_match(
        ["Alice", "Bob"],
        player_ids=[p1, p2],
        session_id=sid,
    )
    competitors = engine.snapshot().competitors
    assert {c.player_id for c in competitors} == {p1, p2}
    result = engine.build_game_result()
    assert result is None
