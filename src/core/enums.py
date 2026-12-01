"""Core enumerations for Reaction Paper."""

from __future__ import annotations

from enum import Enum


class ExpressionLabel(str, Enum):
    """Recognized facial gesture labels and fallback states."""

    SMILE = "smile"
    SAD = "sad"
    SCREAM = "scream"
    ANGRY = "angry"
    NEUTRAL = "neutral"
    UNKNOWN = "unknown"
    NO_FACE = "no_face"
    MULTIPLE_FACES = "multiple_faces"


class ValidationStatus(str, Enum):
    """Target-expression validation outcomes."""

    IDLE = "idle"
    CORRECT = "correct"
    INCORRECT = "incorrect"
    INSUFFICIENT_SCORE = "insufficient_score"
    AMBIGUOUS = "ambiguous"
    HOLDING = "holding"
    NO_FACE = "no_face"
    MULTIPLE_FACES = "multiple_faces"
    UNSTABLE = "unstable"


class TrackingStatus(str, Enum):
    """Face tracking lifecycle states."""

    INACTIVE = "inactive"
    SEARCHING = "searching"
    TRACKING = "tracking"
    LOST = "lost"


class TrackingState(str, Enum):
    """Multi-face spatial track lifecycle (Phase 4)."""

    NEW = "new"
    TENTATIVE = "tentative"
    TRACKED = "tracked"
    OCCLUDED = "occluded"
    LOST = "lost"
    AMBIGUOUS = "ambiguous"
    REASSIGNMENT_REQUIRED = "reassignment_required"
    REMOVED = "removed"


class CameraState(str, Enum):
    """Webcam service states."""

    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    ERROR = "error"
    DISCONNECTED = "disconnected"


class GameState(str, Enum):
    """Single-player gameplay finite-state machine."""

    IDLE = "idle"
    PLAYER_SETUP = "player_setup"
    CAMERA_CHECK = "camera_check"
    READY = "ready"
    COUNTDOWN = "countdown"
    ROUND_ACTIVE = "round_active"
    ROUND_SUCCESS = "round_success"
    ROUND_FAILED = "round_failed"
    ROUND_TRANSITION = "round_transition"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    EXITED = "exited"
    ERROR = "error"


class DifficultyLevel(str, Enum):
    """Selectable difficulty profiles."""

    EASY = "easy"
    NORMAL = "normal"
    HARD = "hard"


class RoundResultStatus(str, Enum):
    """Terminal outcome for a completed round."""

    CORRECT = "correct"
    TIMEOUT = "timeout"
    ABORTED = "aborted"


class FailureReason(str, Enum):
    """Why an unsuccessful round ended."""

    NONE = "none"
    INCORRECT_EXPRESSION = "incorrect_expression"
    INSUFFICIENT_SCORE = "insufficient_score"
    NO_FACE = "no_face"
    AMBIGUOUS = "ambiguous"
    UNKNOWN = "unknown"
    CAMERA_ERROR = "camera_error"
    AI_ERROR = "ai_error"
    USER_ABORT = "user_abort"
