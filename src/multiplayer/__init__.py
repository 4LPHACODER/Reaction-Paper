"""Local multiplayer domain models and session orchestration (Phase 4)."""

from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult
from src.multiplayer.multiplayer_manager import MultiplayerManager
from src.multiplayer.multiplayer_session import MultiplayerSession, PlayerRegistration
from src.multiplayer.multiplayer_state import MultiplayerState, assert_transition
from src.multiplayer.player_assignment import PlayerAssignment, PlayerAssignmentError
from src.multiplayer.player_detection_result import PlayerDetectionResult
from src.multiplayer.player_slot import AssignmentStatus, PlayerSlot

__all__ = [
    "AssignmentStatus",
    "MultiplayerConfig",
    "MultiplayerDetectionResult",
    "MultiplayerManager",
    "MultiplayerSession",
    "MultiplayerState",
    "PlayerAssignment",
    "PlayerAssignmentError",
    "PlayerDetectionResult",
    "PlayerRegistration",
    "PlayerSlot",
    "assert_transition",
]
