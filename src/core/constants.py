"""Non-environment constants for Reaction Paper Phase 1."""

from __future__ import annotations

from src.core.enums import ExpressionLabel

# Weighted blendshape contributions for heuristic expression scoring.
EXPRESSION_WEIGHTS: dict[ExpressionLabel, dict[str, float]] = {
    ExpressionLabel.SMILE: {
        "mouthSmileLeft": 0.40,
        "mouthSmileRight": 0.40,
        "cheekSquintLeft": 0.10,
        "cheekSquintRight": 0.10,
    },
    ExpressionLabel.SAD: {
        "mouthFrownLeft": 0.28,
        "mouthFrownRight": 0.28,
        "browInnerUp": 0.24,
        "mouthLowerDownLeft": 0.10,
        "mouthLowerDownRight": 0.10,
    },
    ExpressionLabel.SCREAM: {
        "jawOpen": 0.60,
        "mouthStretchLeft": 0.12,
        "mouthStretchRight": 0.12,
        "eyeWideLeft": 0.08,
        "eyeWideRight": 0.08,
    },
    ExpressionLabel.ANGRY: {
        "browDownLeft": 0.22,
        "browDownRight": 0.22,
        "eyeSquintLeft": 0.14,
        "eyeSquintRight": 0.14,
        "mouthPressLeft": 0.14,
        "mouthPressRight": 0.14,
    },
}

TARGET_EXPRESSIONS: tuple[ExpressionLabel, ...] = (
    ExpressionLabel.SMILE,
    ExpressionLabel.SAD,
    ExpressionLabel.SCREAM,
    ExpressionLabel.ANGRY,
)

# If the top two qualifying scores are within this margin, treat as ambiguous.
AMBIGUITY_MARGIN = 0.08

# Overlay BGR colors for OpenCV drawing (B, G, R).
# BGR colors aligned with design-system success / error / information tokens.
OVERLAY_COLOR_CORRECT = (94, 197, 34)  # #22C55E
OVERLAY_COLOR_INCORRECT = (68, 68, 239)  # #EF4444
OVERLAY_COLOR_WARNING = (238, 211, 34)  # #22D3EE
OVERLAY_COLOR_INACTIVE = (134, 115, 104)  # #687386 muted

# Official MediaPipe Face Landmarker model bundle.
FACE_LANDMARKER_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)

LOG_MAX_BYTES = 2_000_000
LOG_BACKUP_COUNT = 5
