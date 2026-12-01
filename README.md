# Reaction Paper

AI-powered desktop game that uses real-time computer vision to recognize and validate facial expressions through a webcam.

**Current release:** **v1.1.0** (Phase 7 foundation + expression/gameplay hardening — see [`docs/PHASE_1_1.md`](docs/PHASE_1_1.md))

**Readiness:** RELEASE CANDIDATE — ADDITIONAL VERIFICATION REQUIRED (Windows build and live webcam UAT not verified on this pass).

Tagline: **Your Face. Your Reactions. Your Score.**

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Core application |
| OpenCV (`opencv-contrib-python` via MediaPipe) | Webcam and frame processing |
| MediaPipe Tasks Vision | Local Face Landmarker + blendshapes |
| NumPy | Numerical operations |
| PySide6 (+ QtPdf / QtPrintSupport) | Desktop GUI, PDF preview, print |
| ReportLab | A4 PDF generation |
| pypdf | PDF validation in tests |
| python-dotenv | `.env` configuration |
| Pillow | Capture and report image utilities |
| pytest | Automated tests |
| Ruff | Lint and format |

All facial processing is local and offline. No paid cloud facial recognition APIs are used.

## System Requirements

- Fedora Linux (developed/tested target)
- Python **3.11.x** (do not use Fedora system Python 3.14 for this project)
- Webcam for live gameplay (optional for unit tests)
- ~500 MB disk for virtualenv + model

## Quick Start (Fedora)

```bash
cd ~/4FUN/Reaction_Paper
bash scripts/setup.sh
source .venv/bin/activate
python main.py
```

### Installed Linux build (optional)

After `bash scripts/build_linux.sh`:

```bash
bash packaging/linux/install.sh   # ~/.local/bin/ReactionPaper
```

See [`docs/DEPLOYMENT_GUIDE.md`](docs/DEPLOYMENT_GUIDE.md). Tarball checksum: `dist/SHA256SUMS.txt`  
(`7f941f5300b946a3e5c6bbeeaa277c71f4810f2e3c0b62b82a057e57bc166a7e` for `ReactionPaper-v1.0.0-linux-x86_64.tar.gz`).

If `python3.11` is not on PATH:

```bash
export PYTHON_BIN="$HOME/.local/bin/python3.11"
bash scripts/setup.sh
```

### Optional Fedora packages

```bash
sudo dnf install gcc gcc-c++ mesa-libGL libxkbcommon libxcb qt6-qtbase
sudo dnf install v4l-utils  # optional
```

## Single-Player Gameplay

1. Launch the app and choose **Single Player** or **Multiplayer**
2. Single player: enter a name, difficulty, optional capture consent, then play timed rounds
3. Multiplayer (2–4): register names and per-player consent → calibrate/assign faces → AI detection test (no competitive scoring yet)
4. Review single-player results; preview / download / print Reaction Paper PDFs when export is enabled
5. Use **Report History** for past PDFs; **AI Testing Dashboard** for single-face calibration

### Local Multiplayer (Phase 4–5)

- Shared webcam; temporary spatial tracks + seat assignment
- **Reaction Race** and **Reaction Survival** competitive matches
- Independent scores, shared timers, rankings, winner declaration
- Per-player + group photo consent; multiplayer A4 PDFs; local match history
- See [`docs/MULTIPLAYER_GAME_RULES.md`](docs/MULTIPLAYER_GAME_RULES.md)

### Local Multiplayer Detection (Phase 4)

- Shared webcam only; one AI pass detects up to four faces
- Temporary spatial tracks + left-to-right (or manual) seat assignment — not biometric ID
- Independent expression scores and hold validation per player
- Per-player photo consent (default off); capture tests crop one face at a time
- See [`docs/MULTIPLAYER_ARCHITECTURE.md`](docs/MULTIPLAYER_ARCHITECTURE.md)

### Difficulty

| | Easy | Normal | Hard |
|---|---:|---:|---:|
| Rounds | 4 | 8 | 12 |
| Time / round | 8 s | 5 s | 3 s |
| Match threshold | 65% | 80% | 90% |
| Hold duration | 300 ms | 500 ms | 800 ms |

### Scoring

- Correct reaction: 100 base points
- Speed bonus: up to 50 points based on remaining time
- Streak bonus: +25 points every 3 consecutive correct reactions
- Timeout / failed round: 0 points (streak resets)

See [`docs/GAME_MECHANICS.md`](docs/GAME_MECHANICS.md) for full formulas and state machine details.

## AI Model

Official MediaPipe Face Landmarker bundle:

```bash
source .venv/bin/activate
python scripts/download_models.py
```

Local path: `models/face_landmarker.task`

## Image Capture Consent

- Capture is **opt-in** and unchecked by default
- Without consent, gameplay still works and no photos are saved
- With consent, cropped reaction JPEGs are stored under `storage/captures/`
- Photos stay local; nothing is uploaded
- Results screen can delete that session’s captures
- PDFs never embed face images without consent (placeholders only)

## Reaction Paper PDFs

- Local A4 reports via ReportLab (`photobooth` / `classic` / `minimal`)
- Round PDFs optional (`PDF_AFTER_EACH_ROUND`); consolidated game PDF after `finish_and_save()` (`PDF_AFTER_GAME`)
- Async `ReportWorker` keeps gameplay UI responsive
- In-app QtPdf preview with system-viewer fallback; Save As and print from results/preview
- Managed files under `storage/reports/` + `storage/report_metadata/` (gitignored)

See [`docs/PDF_GENERATION.md`](docs/PDF_GENERATION.md) for templates, consent rules, and config.

## Session Storage

When `SAVE_SESSION_RESULTS=true`, completed games write JSON to `storage/sessions/session_<uuid>.json` (`schema_version: "2.0"`). Captures, sessions, and reports are gitignored.

## Environment Configuration

Copy `.env.example` to `.env` if needed. Phase 2 difficulty profiles (`EASY_*`, `NORMAL_*`, `HARD_*`) and Phase 3 `PDF_*` / `ENABLE_PDF_*` keys override defaults. Missing keys fall back to Settings defaults without overwriting customized earlier-phase values.

## Testing

```bash
source .venv/bin/activate
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -v
pip install -r requirements-dev.txt   # includes pytest-cov, pyinstaller
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q --cov=src --cov-report=term
python scripts/health_check.py
python -m ruff check .
python -m ruff format --check .
```

Latest automated run: **280 passed** (offscreen). See [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md).

## Privacy, security, and license

- On-device inference only; no telemetry; no raw video recordings
- Webcam stops when the app closes; no biometric identity recognition
- [`PRIVACY.md`](PRIVACY.md) · [`SECURITY.md`](SECURITY.md) · [`LICENSE`](LICENSE) (MIT)

## Troubleshooting

See [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) for camera, PDF, packaging, and multiplayer issues.

## v1.1 highlights

- **Hybrid Sad recognition** — brow, frown, and pout patterns beyond legacy weights ([`docs/V1_1_BASELINE_AI.md`](docs/V1_1_BASELINE_AI.md))
- **Rhythm mode** — optional beat-aligned round times; set `MUSIC_BPM` or supply your own track ([`assets/music/README.md`](assets/music/README.md))
- **Continuous capture** — deduplicated reaction moments for PDF reports
- **Faster Hard flow** — shorter inter-round UI when per-round countdown is off

## Known limitations (v1.1.0)

- **Windows:** build/install scripts exist; not built or tested on the Fedora dev host
- **Hardware UAT:** live webcam sessions, printing, and long-run stability not sign-off tested
- **Expression accuracy:** validated via unit tests and synthetic profiles — no live accuracy percentage claim
- **Background music:** not bundled; you must add a lawful audio file locally
- **CI vs Fedora:** Linux CI uses Ubuntu; Qt/plugin behavior may differ from Fedora workstation

## Roadmap

1. Phase 1 — Foundation + expression recognition (complete)
2. Phase 2 — Single-player gameplay and scoring (complete)
3. Phase 3 — A4 PDF reaction paper generation (complete)
4. Phase 4 — Local multiplayer face detection (complete)
5. Phase 5 — Competitive multiplayer (complete)
6. Phase 6 — Advanced UI/UX (complete)
7. Phase 7 — Optimization, testing, deployment (complete — release candidate)
8. **v1.1.0** — Expression & gameplay hardening ([`docs/PHASE_1_1.md`](docs/PHASE_1_1.md))

## Docs

- [`docs/GAME_MECHANICS.md`](docs/GAME_MECHANICS.md)
- [`docs/AI_ARCHITECTURE.md`](docs/AI_ARCHITECTURE.md)
- [`docs/PDF_GENERATION.md`](docs/PDF_GENERATION.md)
- [`docs/MULTIPLAYER_ARCHITECTURE.md`](docs/MULTIPLAYER_ARCHITECTURE.md)
- [`docs/MULTIPLAYER_GAME_RULES.md`](docs/MULTIPLAYER_GAME_RULES.md)
- [`docs/MULTIPLAYER_PDF_REPORTS.md`](docs/MULTIPLAYER_PDF_REPORTS.md)
- [`docs/PHASE_1.md`](docs/PHASE_1.md)
- [`docs/PHASE_2.md`](docs/PHASE_2.md)
- [`docs/PHASE_3.md`](docs/PHASE_3.md)
- [`docs/PHASE_4.md`](docs/PHASE_4.md)
- [`docs/PHASE_5.md`](docs/PHASE_5.md)
- [`docs/PHASE_6.md`](docs/PHASE_6.md)
- [`docs/PHASE_7.md`](docs/PHASE_7.md)
- [`docs/PHASE_1_1.md`](docs/PHASE_1_1.md)
- [`docs/V1_1_BASELINE_AI.md`](docs/V1_1_BASELINE_AI.md)
- [`CHANGELOG.md`](CHANGELOG.md)
- [`docs/USER_MANUAL.md`](docs/USER_MANUAL.md)
- [`docs/DEPLOYMENT_GUIDE.md`](docs/DEPLOYMENT_GUIDE.md)
- [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md)
- [`docs/PERFORMANCE_REPORT.md`](docs/PERFORMANCE_REPORT.md)
- [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md)
- [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md)
- [`docs/UI_UX_GUIDELINES.md`](docs/UI_UX_GUIDELINES.md)
- [`docs/ACCESSIBILITY.md`](docs/ACCESSIBILITY.md)
- [`docs/ASSET_LICENSES.md`](docs/ASSET_LICENSES.md)
- [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md)
