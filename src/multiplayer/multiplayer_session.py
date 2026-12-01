"""Active local multiplayer session and state transitions."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.core.exceptions import PlayerNameError
from src.game.player import validate_player_name
from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.multiplayer_state import MultiplayerState, assert_transition
from src.multiplayer.player_slot import AssignmentStatus, PlayerSlot


@dataclass
class PlayerRegistration:
    """Input for creating a slot."""

    player_name: str
    capture_consent: bool = False


@dataclass
class MultiplayerSession:
    """Authoritative multiplayer session metadata."""

    session_id: UUID
    slots: list[PlayerSlot]
    state: MultiplayerState = MultiplayerState.IDLE
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    assignments_confirmed: bool = False

    @classmethod
    def create_from_registrations(
        cls,
        registrations: list[PlayerRegistration],
        config: MultiplayerConfig,
        *,
        session_id: UUID | None = None,
    ) -> MultiplayerSession:
        if not (config.min_players <= len(registrations) <= config.max_players):
            raise PlayerNameError(
                f"Player count must be between {config.min_players} and {config.max_players}"
            )
        seen_names: set[str] = set()
        slots: list[PlayerSlot] = []
        for index, reg in enumerate(registrations, start=1):
            name = validate_player_name(reg.player_name)
            if name.lower() in seen_names:
                raise PlayerNameError("Duplicate player names are not allowed")
            seen_names.add(name.lower())
            color = (
                config.player_colors[index - 1] if index <= len(config.player_colors) else "#888888"
            )
            slots.append(
                PlayerSlot(
                    slot_number=index,
                    player_id=uuid4(),
                    player_name=name,
                    display_color=color,
                    capture_consent=reg.capture_consent,
                )
            )
        sid = session_id or uuid4()
        session = cls(session_id=sid, slots=slots, state=MultiplayerState.PLAYER_SETUP)
        return session

    def transition(self, target: MultiplayerState) -> None:
        assert_transition(self.state, target)
        self.state = target

    def reset_tracking_state(self) -> None:
        for slot in self.slots:
            slot.assigned_track_id = None
            slot.assignment_status = AssignmentStatus.UNASSIGNED
            slot.is_ready = False
            slot.ready_warning = None
            slot._ready_since = None
        self.assignments_confirmed = False

    def assigned_count(self) -> int:
        return sum(1 for slot in self.slots if slot.assigned_track_id is not None)

    def ready_count(self) -> int:
        return sum(1 for slot in self.slots if slot.is_ready)
