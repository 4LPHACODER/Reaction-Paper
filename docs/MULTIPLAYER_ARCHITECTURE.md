# Multiplayer Architecture (Phase 4)

Local multiplayer uses **one shared webcam** and **one MediaPipe Face Landmarker pass** per processed frame. Temporary spatial tracks identify seats for a session—not biometric identity.

## Pipeline

```text
Shared Webcam → FramePacket → Multi-Face Landmarker
        → FaceObservation[] → MultiFaceTracker
        → Player Slot Assignment → Per-Slot Expression Processors
        → MultiplayerDetectionResult → Overlay + Dashboard
```

## Face observations

`FaceObservation` is frame-scoped: landmarks, blendshapes, normalized bbox, center, size. Observation IDs are **not** player identities. MediaPipe face order is never treated as stable identity.

## Temporary tracking

`MultiFaceTracker` associates observations across frames with:

- **IoU** of normalized bounding boxes (safe for zero-area boxes)
- **Normalized center distance**
- **Association cost** = `0.60 × (1 − IoU) + 0.40 × distance`
- **One-to-one** exhaustive assignment for N ≤ 4
- **Ambiguity margin** — near-tied costs freeze validation and request reassignment

Lifecycle: `NEW` → `TENTATIVE` → `TRACKED` → `OCCLUDED` / `LOST` / `AMBIGUOUS` / `REASSIGNMENT_REQUIRED` → `REMOVED`.

No face embeddings, identity databases, or persistent biometric storage.

## Player-slot assignment

- Auto: left-to-right in **mirrored preview** coordinates after stable tracks
- Manual: assign / swap / clear with uniqueness checks
- Assignments lock after confirmation; ordinary head motion does not reshuffle seats
- Crossing / ambiguity → pause validation for affected slots

## Expression isolation

Each seat has its own `PlayerExpressionProcessor` (`ExpressionClassifier` + `GestureValidator` with `allow_multiple_faces=True`). Shared or individual target modes are for AI testing only—no competitive scoring in Phase 4.

Tracking loss or reassignment resets that seat’s hold/smoothing state only.

## Capture consent

Per-player opt-in (default off). `MultiplayerCapture` crops the assigned bbox only, rejects overlap/ambiguity/missing consent, and stores under `storage/captures/multiplayer/session_<uuid>/player_NNN/`.

## Mode switching

`num_faces` is fixed at MediaPipe init. Switching single ↔ multi calls `FaceDetector.reconfigure_max_faces()` (close + reinitialize). `CameraWorker.set_pipeline_mode("single"|"multi")` owns that transition.

## Performance

Latest-frame processing when inference cannot keep up. Target roughly 15–30 processed FPS depending on hardware and face count—measure; do not claim guarantees.

## Limitations

- Spatial tracks can swap under heavy occlusion or close crossings; manual reassignment is required when ambiguous
- MediaPipe returns at most `MULTIPLAYER_MAX_FACES` faces
- Competitive rounds, multiplayer PDFs, and online sync are Phase 5+
