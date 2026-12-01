# Phase 1 — Completion Record

## Completed Features

- Modular Python project layout with `config`, `src/{ai,camera,core,ui,utils}`, `scripts`, `tests`, `docs`
- Python 3.11 virtual environment and dependency pinning
- `.env` / `.env.example` configuration via typed `Settings`
- Official MediaPipe Face Landmarker model download + load verification
- Real-time webcam service (OpenCV) with mirror, start/stop/release
- Face landmarks + blendshape extraction (`RunningMode.VIDEO`)
- Heuristic classification for smile / sad / scream / angry
- Gesture validation with match threshold and hold duration
- PySide6 Phase 1 AI testing dashboard
- Rotating file logging under `storage/logs/`
- Automated tests for settings, classifier, validator, and mocked camera paths
- Fedora setup automation (`scripts/setup.sh`, `check_environment.py`)

## Implementation Decisions

- Use MediaPipe Tasks Face Landmarker (`mediapipe==1.2.3`) instead of legacy solutions
- Prefer `VIDEO` mode + monotonic timestamps; keep only the latest frame in the worker loop
- Do not install `opencv-python` separately; rely on MediaPipe’s `opencv-contrib-python`
- Bootstrap with explicit Python 3.11 (uv-managed on this machine); refuse system Python 3.14
- Match score is a heuristic indicator, not a calibrated probability
- Validation checks incorrect expression before insufficient score so wrong gestures stay `INCORRECT`

## Automated Test Results

Command:

```bash
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -v
python -m ruff check .
python -m ruff format --check .
```

Actual results (2026-12-01):

- pytest: **31 passed**
- ruff check: **All checks passed**
- ruff format --check: **32 files already formatted**

## Webcam Testing Results

- No `/dev/video*` device was available in the implementation environment
- Live webcam feed / gesture calibration against a physical camera was **not executed**
- FaceDetector smoke test on a blank RGB frame succeeded (0 faces, ~12 ms inference on CPU)

## Known Limitations

- Expression thresholds are initial calibration values and may need tuning per user/camera
- Heuristic blendshape scoring can confuse overlapping exaggerated gestures
- Phase 1 is a development dashboard, not the final game UI
- Hand tracking remains disabled (`ENABLE_HAND_TRACKING=false`)
- Live webcam acceptance criteria pending availability of a camera device

## Outstanding Issues

- None blocking automated verification
- Manual end-to-end webcam acceptance still required on hardware with a camera

## Phase 2 Prerequisites

- Stable Phase 1 validation API (`GestureValidator` + `DetectionResult`)
- Configurable hold duration and match threshold
- Camera worker lifecycle that can be started/stopped cleanly
- Documented expression labels ready for challenge generation

Phase 2 may introduce rounds/scoring without changing the core AI scoring modules.
