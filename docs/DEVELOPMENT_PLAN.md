# Reaction Paper — Development Plan

## Vision

Build an AI-powered desktop game that challenges players to perform facial reactions on cue, then produces shareable A4 “reaction paper” PDF reports.

## Phases

### Phase 1 — Foundation and AI Facial Expression Recognition (complete)

- Project architecture, virtualenv, `.env` settings
- Webcam + MediaPipe Face Landmarker
- Smile / Sad / Scream / Angry gesture recognition
- Manual target validation dashboard (PySide6)
- Logging, tests, documentation

### Phase 2 — Single-Player Gameplay and Scoring (complete)

- Timed expression challenges
- Scoring and difficulty
- Round flow built on Phase 1 validation primitives
- Consented reaction capture + JSON sessions for Phase 3

### Phase 3 — Reaction Paper PDF Generation (complete)

- Immutable `ReportData` from Phase 2 `GameResult` / `RoundResult`
- ReportLab A4 templates (photobooth / classic / minimal)
- Async `ReportWorker`, QtPdf preview, Save As, print, history
- Consent-safe image embedding; managed storage under `storage/reports/`

### Phase 4 — Local Multiplayer Face Detection (complete)

- Multi-face MediaPipe observations + spatial `MultiFaceTracker`
- Player slots, auto/manual assignment, readiness, isolated expression processors
- Multiplayer setup / calibration / detection UI (no competitive scoring)
- Per-player capture consent; shared-camera `CameraWorker` multi pipeline

### Phase 5 — Competitive Multiplayer Gameplay (complete)

- Reaction Race and Reaction Survival on shared webcam
- Shared timers, per-player scoring/rankings, fair-play recovery
- Multiplayer PDFs + SQLite match-history index

### Phase 6 — Advanced UI/UX Enhancement (complete)

- Design tokens, ThemeManager, dark/light QSS, animations, synthetic SFX
- Shell screens (splash, onboarding, settings, how-to-play, credits)
- Gameplay chrome polish, accessibility shortcuts, fullscreen/presentation modes
- User prefs JSON overlay; reduced motion and high-contrast hooks

See [`PHASE_6.md`](PHASE_6.md), [`ACCESSIBILITY.md`](ACCESSIBILITY.md), [`DESIGN_SYSTEM.md`](DESIGN_SYSTEM.md).

### Phase 7 — Optimization, Testing, and Deployment (complete)

- Unified v1.0.0, resource paths, production settings, health checks
- PyInstaller Linux bundle, CI workflows, benchmark scripts
- 276+ automated tests, performance bounds tests, deployment docs
- **Readiness:** RELEASE CANDIDATE — ADDITIONAL VERIFICATION REQUIRED (Windows + hardware UAT pending)

See [`PHASE_7.md`](PHASE_7.md), [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md), [`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md).

### v1.1.0 — Post–Phase 7 hardening (2026-12-01)

- Hybrid expression classifier and Sad pattern fixes grounded in [`V1_1_BASELINE_AI.md`](V1_1_BASELINE_AI.md)
- Rhythm mode, optional BGM, continuous capture, and gameplay UX polish for Hard inter-round flow
- Version **1.1.0**; completion record [`PHASE_1_1.md`](PHASE_1_1.md)

## Architectural Principles

- Modular OOP with clear package boundaries (`ai`, `camera`, `game`, `capture`, `results`, `reports`, `ui`, `core`, `utils`)
- Local/offline AI only; no cloud PDF services
- Privacy-first defaults (consent gates image embed)
- Configuration via `.env`, not hardcoded constants
- Phase isolation: do not implement future phases early as fake placeholders
- Game scores owned by `GameEngine`; report layer never mutates results
