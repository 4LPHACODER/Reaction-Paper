# Changelog

All notable changes to Reaction Paper are documented here. Versions align with development **phases**; **1.1.x** denotes post–Phase 7 gameplay/AI hardening.

## [1.1.0] — Expression & gameplay hardening — 2026-12-01

### Added

- Hybrid expression classifier (Sad patterns A/B/C, geometry hooks) — see [`docs/PHASE_1_1.md`](docs/PHASE_1_1.md) and [`docs/V1_1_BASELINE_AI.md`](docs/V1_1_BASELINE_AI.md)
- Target-aware validation and optional neutral baseline subtraction
- Rhythm mode round durations tied to beat timelines; manual `MUSIC_BPM` fallback
- Background music manager integration (user-supplied track under `assets/music/`)
- Continuous capture with deduplication and moment selection for reports
- `tests/test_hybrid_expression.py`, beat timeline and audio manager tests

### Changed

- Application version **1.1.0** (`src/core/version.py`, `pyproject.toml`, `.env` template)
- Sad classify threshold and smoothing defaults tuned for playability (classify 0.38, window 3)
- Single-player game screen: lighter inter-round overlay when `ENABLE_COUNTDOWN_EVERY_ROUND` is false

### Known limitations

- Live webcam accuracy not re-benchmarked as a single headline percentage; synthetic profiles + unit tests only
- BGM asset not bundled; rhythm beat detection from arbitrary MP3 may require manual BPM
- v1.0.0 RC caveats (Windows build, long-session UAT) still apply

## [1.0.0] — Phase 7 — 2026-12-01

### Added

- PyInstaller Linux onedir bundle, tarball, SHA256 checksums, per-user `install.sh`
- `src/core/resource_manager.py`, production settings, health check CLI
- Phase 7 diagnostics, performance microbenchmarks, bounded-resource tests
- Deployment, test, performance, user, troubleshooting, and release documentation

### Changed

- Unified application version **1.0.0** (`src/core/version.py`)
- README and credits updated for Phase 7; MIT license attribution

### Known limitations

- Windows packaging scripts prepared; not verified on Fedora
- Live webcam UAT, print, and long-session stability not sign-off tested

**Readiness:** RELEASE CANDIDATE — ADDITIONAL VERIFICATION REQUIRED

## [0.6.0] — Phase 6 — 2025–2026

### Added

- Design system, ThemeManager, dark/light QSS, animations, synthetic SFX
- Shell: splash, onboarding, home utilities, settings, how-to-play, credits
- Accessibility shortcuts, reduced motion / high contrast hooks, UI preferences JSON
- Gameplay chrome polish, confetti, presentation/fullscreen modes

## [0.5.0] — Phase 5

### Added

- Competitive multiplayer: Reaction Race, Reaction Survival
- Shared timers, per-player scoring, rankings, winner flow
- Multiplayer PDFs, SQLite match history, fair-play recovery
- Competitive UI screens and report templates

## [0.4.0] — Phase 4

### Added

- Multi-face detection and spatial `MultiFaceTracker`
- Multiplayer setup, calibration, detection test pipeline
- Per-player capture consent, shared `CameraWorker` multi mode
- Player readiness and seat assignment (auto/manual)

## [0.3.0] — Phase 3

### Added

- ReportLab A4 Reaction Paper PDFs (photobooth / classic / minimal)
- `ReportWorker` async generation, QtPdf preview, Save As, print hooks
- Report history, consent-safe image embedding, managed `storage/reports/`

## [0.2.0] — Phase 2

### Added

- Single-player timed rounds, scoring, difficulty profiles
- `GameEngine`, streak/speed bonuses, session JSON export
- Opt-in reaction capture under `storage/captures/`

## [0.1.0] — Phase 1 — Initial

### Added

- Project scaffold, MediaPipe Face Landmarker, expression classifier
- Webcam pipeline, PySide6 validation dashboard, logging, pytest baseline
- Smile / Sad / Scream / Angry recognition, local-only AI

[1.1.0]: https://github.com/example/reaction-paper/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/example/reaction-paper/compare/v0.6.0...v1.0.0
[0.6.0]: https://github.com/example/reaction-paper/compare/v0.5.0...v0.6.0