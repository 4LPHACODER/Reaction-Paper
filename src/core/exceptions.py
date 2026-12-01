"""Custom exceptions for Reaction Paper Phase 1."""

from __future__ import annotations


class ReactionPaperError(Exception):
    """Base exception for Reaction Paper."""


class ConfigurationError(ReactionPaperError):
    """Raised when environment configuration is missing or invalid."""


class CameraError(ReactionPaperError):
    """Raised for camera initialization or runtime failures."""


class CameraDisconnectedError(CameraError):
    """Raised when an active camera disconnects."""


class ModelError(ReactionPaperError):
    """Raised for AI model path/load failures."""


class ModelNotFoundError(ModelError):
    """Raised when the Face Landmarker model file is missing."""


class ModelDownloadError(ModelError):
    """Raised when the Face Landmarker model cannot be downloaded."""


class ModelInvalidError(ModelError):
    """Raised when the Face Landmarker model cannot be loaded."""


class FaceDetectionError(ReactionPaperError):
    """Raised when face detection inference fails unexpectedly."""


class FrameProcessingError(ReactionPaperError):
    """Raised when webcam frame preprocessing fails."""


class WorkerError(ReactionPaperError):
    """Raised when a background worker fails."""


class InvalidStateTransitionError(ReactionPaperError):
    """Raised when a game state transition is not permitted."""


class PlayerNameError(ReactionPaperError):
    """Raised when a player name fails validation."""
