# Test Report — Reaction Paper v1.0.0 (Phase 7)

**Generated:** 2026-12-01  
**Host:** Fedora 44 (Linux 6.19.10), Python 3.11.18, `QT_QPA_PLATFORM=offscreen`

## Automated suite summary

| Metric | Result |
|--------|--------|
| **Total tests** | **280 passed**, 0 failed, 0 skipped (full `tests/`, incl. 4 performance bounds tests) |
| **Duration** | ~31–63 s (depends on coverage instrumentation) |
| **Lint** | `ruff check` on `src`, `config`, `tests` (see CI) |
| **Coverage** | **~69%** line coverage on `src/` (`pytest --cov=src`; `pytest-cov` in `requirements-dev.txt`) |

### Coverage note

Coverage was measured on the developer workstation with:

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
QT_QPA_PLATFORM=offscreen pytest tests/ -q --cov=src --cov-report=term
```

Lower coverage on large UI modules (`main_window`, gameplay screens, `report_worker` runtime loop) is expected; logic-heavy packages (`game`, `multiplayer`, `ai`, `reports` builders) are well exercised.

## Health check (CLI)

Command: `python scripts/health_check.py` (camera/audio optional flags off by default)

| Check | Status |
|-------|--------|
| `python_version` | PASS |
| `core_imports` | PASS |
| `face_model` | PASS |
| `storage_writable` | PASS |
| `settings` | PASS |
| `qt_bindings` | PASS |
| `pdf_deps` | PASS |
| `assets` | PASS |
| `camera` | SKIP (not requested) |
| `audio` | SKIP (not requested) |

**Required checks:** all PASS (`all_required_pass`).

## Expression evaluation

| Area | Status |
|------|--------|
| Unit tests (classifier, validator, fixtures) | PASS |
| Synthetic benchmark loops (`scripts/benchmark.py`) | Measured (no live webcam) |
| Live webcam expression UAT | **NOT TESTED** in this pass |

## Packaging verification

| Item | Status |
|------|--------|
| `python scripts/verify_build.py` on `dist/ReactionPaper/` | PASS (per `docs/PACKAGING_STATUS.md`) |
| Linux tarball SHA256 | `7f941f5300b946a3e5c6bbeeaa277c71f4810f2e3c0b62b82a057e57bc166a7e` (`dist/SHA256SUMS.txt`) |

## Manual UAT matrix

| Scenario | Status | Notes |
|----------|--------|-------|
| Fresh venv + `pytest` | PASS | 276 automated |
| Single-player full session (live camera) | **NOT TESTED** | No scripted UAT this pass |
| Multiplayer Race/Survival (live camera) | **NOT TESTED** | |
| Webcam calibration / AI dashboard (live) | **NOT TESTED** | |
| PDF preview / Save As / system viewer | Partial | Covered by unit/integration tests; no manual printer |
| Print dialog (Qt print) | **NOT TESTED** | |
| Long session (30+ min) stability | **NOT TESTED** | |
| Windows installer / `.exe` | **NOT TESTED** | Scripts prepared only on Fedora host |
| Clean-machine Linux install (`install.sh`) | **NOT TESTED** | Build artifacts produced locally |
| Accessibility keyboard-only walkthrough | Partial | Automated a11y tests in `tests/test_a11y_phase6.py` |

## Performance micro-tests

`tests/performance/test_bounded_resources.py` — confetti particle cap, report queue max 2, camera latest-frame overwrite.

## Readiness

Automated quality gates for Linux development builds are **green**. Hardware-dependent and Windows distribution paths remain **unverified**; see `docs/PHASE_7.md` and `docs/RELEASE_CHECKLIST.md`.