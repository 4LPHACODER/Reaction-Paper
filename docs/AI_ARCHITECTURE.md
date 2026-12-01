# AI Architecture — Phase 1

## Overview

Reaction Paper Phase 1 recognizes four performed facial gestures from a live webcam stream:

- Smile
- Sad
- Scream
- Angry

Fallback labels: `NEUTRAL`, `UNKNOWN`, `NO_FACE`, `MULTIPLE_FACES`.

The system recognizes **performed facial gestures**. It does **not** claim to identify a person’s emotions, intentions, personality, or mental state.

## Facial Landmark Detection

MediaPipe Tasks Vision **Face Landmarker** runs in `VIDEO` mode:

1. Convert each OpenCV BGR frame to RGB
2. Wrap as `mp.Image` (SRGB)
3. Call `detect_for_video(image, timestamp_ms)` with strictly increasing timestamps
4. Read 478 face landmarks and optional blendshape categories

Configuration comes from `.env`:

- `FACE_DETECTION_CONFIDENCE`
- `FACE_PRESENCE_CONFIDENCE`
- `TRACKING_CONFIDENCE`
- `MAX_FACES` (Phase 1 default: 1)
- `ENABLE_BLENDSHAPES=true`

## Blendshape Extraction

When blendshapes are enabled, MediaPipe returns 52 ARKit-style coefficients in roughly `[0, 1]`.

`expression_features.blendshapes_to_dict()` converts category objects into a `dict[str, float]` used by the classifier.

Important MediaPipe note: `*Left` / `*Right` blendshapes are relative to the **subject**, not the viewer. The Phase 1 formulas are bilateral, which reduces mirror sensitivity.

## Expression Scoring Formulas

Heuristic weighted sums (clamped to `[0.0, 1.0]`):

### Smile

```text
0.40 × mouthSmileLeft
+ 0.40 × mouthSmileRight
+ 0.10 × cheekSquintLeft
+ 0.10 × cheekSquintRight
```

### Sad

```text
0.35 × mouthFrownLeft
+ 0.35 × mouthFrownRight
+ 0.30 × browInnerUp
```

### Scream

```text
0.65 × jawOpen
+ 0.10 × mouthStretchLeft
+ 0.10 × mouthStretchRight
+ 0.075 × eyeWideLeft
+ 0.075 × eyeWideRight
```

Scream detection is visual only (jaw/mouth opening). No microphone input is used.

### Angry

```text
0.25 × browDownLeft
+ 0.25 × browDownRight
+ 0.15 × eyeSquintLeft
+ 0.15 × eyeSquintRight
+ 0.10 × mouthPressLeft
+ 0.10 × mouthPressRight
```

These scores are **match indicators**, not statistically calibrated confidence probabilities.

## Classification Thresholds

Per-expression thresholds (initial calibration values):

- `SMILE_THRESHOLD` (default 0.60)
- `SAD_THRESHOLD` (default 0.50)
- `SCREAM_THRESHOLD` (default 0.65)
- `ANGRY_THRESHOLD` (default 0.55)

Rules:

1. No face → `NO_FACE`
2. More than one face → `MULTIPLE_FACES`
3. Empty blendshape map → `UNKNOWN`
4. No expression meets its threshold → `NEUTRAL`
5. Two+ expressions meet thresholds and are within `AMBIGUITY_MARGIN` (0.08) → `UNKNOWN`
6. Otherwise → highest qualifying expression

## Temporal Smoothing

`ExpressionClassifier` keeps a rolling window of score vectors (`EXPRESSION_SMOOTHING_WINDOW`, default 5) and classifies on the average. This reduces single-frame flicker.

The history resets when the face is lost or multiple faces appear.

## Expression Validation

`GestureValidator` compares the live classification against a manually selected target:

1. No face / tracking loss → `NO_FACE` and hold reset
2. Ambiguous → `AMBIGUOUS`
3. Detected ≠ target → `INCORRECT`
4. Target score < `EXPRESSION_MATCH_THRESHOLD` → `INSUFFICIENT_SCORE`
5. Otherwise accumulate hold time with `time.monotonic()`
6. After `EXPRESSION_HOLD_MS` of continuous match → `CORRECT`

An expression is never accepted from a single frame when hold duration is > 0.

## Inference Workflow

```text
Webcam (OpenCV)
  → optional horizontal mirror
  → BGR→RGB
  → FaceDetector (MediaPipe VIDEO)
  → ExpressionClassifier
  → GestureValidator
  → DetectionResult
  → Frame overlays + PySide6 preview
```

Processing runs inside `CameraWorker` (`QThread`) so the UI stays responsive. The loop targets `AI_TARGET_FPS` and always works from the latest captured frame rather than growing an unbounded queue.

## Current Model Limitations

- Heuristic blendshape formulas require per-user calibration in some lighting/camera setups
- Strong overlapping gestures can become `UNKNOWN`
- Single-face focus in Phase 1 (`MAX_FACES=1`)
- No identity recognition and no emotion diagnosis claims
- CPU XNNPACK inference; no GPU requirement
- Performance depends on camera, CPU, and resolution

## Phase 7 — Hysteresis, Calibration, FPS, and Tracking

### Expression hysteresis

Optional `enable_expression_hysteresis` lowers the exit threshold for the **current stable** label by `expression_hysteresis_exit_delta` (default 0.05). A new label still must meet the full enter threshold. Blendshape inputs sanitize non-finite values before scoring. `reset()` clears smoothing history and the stable label.

### Session calibration (single-player only)

`ExpressionCalibrationCollector` records bounded score samples (no images) and may suggest slightly lower thresholds via `CalibrationReport.to_session_thresholds()` for the current session. **Multiplayer must keep shared base thresholds** — personalized lowers are not applied in competitive modes.

### Adaptive AI FPS

`CameraWorker` uses `multiplayer_ai_target_fps` in multi pipeline mode. With `enable_adaptive_ai_fps`, sleep intervals track measured inference latency between `ai_min_processing_fps` and `ai_max_processing_fps`. When `ai_drop_stale_frames` is set, results whose frame age exceeds `ai_max_result_age_ms` are skipped.

### Spatial tracking limits

`MultiFaceTracker` association is IOU/center-distance only (no identity). Settings wire `tracking_iou_threshold`, `tracking_iou_weight`, `tracking_max_center_distance`, and related margins; fast motion or overlap can swap or lose tracks.
