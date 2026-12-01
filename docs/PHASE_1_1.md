# Phase 1.1 — Expression & Gameplay Hardening (v1.1.0)

**Version:** 1.1.0  
**Date:** 2026-12-01  
**Baseline reference:** [`V1_1_BASELINE_AI.md`](V1_1_BASELINE_AI.md)

v1.1.0 is a post–Phase 7 feature release focused on **Sad recognition playability**, optional **hybrid classification**, **rhythm-timed rounds**, **background music hooks**, richer **reaction capture**, and PDF/report touch-ups. It does not claim new live-webcam accuracy percentages beyond unit-tested synthetic profiles and existing diagnostics.

## Sad root cause (pre-v1.1)

Documented in [`V1_1_BASELINE_AI.md`](V1_1_BASELINE_AI.md):

1. Legacy weighted-sum Sad score ignored brow-inner and pout patterns; subtle and brow-led frowns classified as **NEUTRAL**.
2. Even a strong frown (~0.54 raw) fell below Normal/Hard **match_threshold** gates (0.80 / 0.90).
3. Validator required `detected == target` before score gating, so NEUTRAL blocked holds.
4. A smoothing window of 5 delayed acceptance (now default 3 in settings).

## Hybrid methodology (v1.1)

When `ENABLE_HYBRID_EXPRESSION_CLASSIFIER=true` (default):

- **Legacy blendshape weights** still contribute baseline scores.
- **Sad patterns A / B / C** — mouth frown, inner-brow lift, pout/pucker — boost Sad when patterns fire (`src/ai/hybrid_expression_classifier.py`).
- Optional **neutral baseline subtraction** and **target-aware validation** align gameplay with the active challenge.
- **Landmark geometry** features augment scream/angry discrimination where configured.

Synthetic tests in `tests/test_hybrid_expression.py` assert pattern detection for strong frown, brow Sad, and pout profiles. These are **not** substitutes for webcam UAT.

## Thresholds in use (defaults)

| Area | Setting | Default |
|------|---------|--------:|
| Classify — Smile / Sad / Scream / Angry | `*_THRESHOLD` | 0.45 / 0.38 / 0.55 / 0.40 |
| Sad pattern gates | mouth / brow / pout / max smile | 0.25 / 0.30 / 0.35 / 0.25 |
| Smoothing window | `EXPRESSION_SMOOTHING_WINDOW` | 3 |
| Easy / Normal / Hard match | per-level profiles | 0.65 / 0.80 / 0.90 |
| Hold ms (easy / normal / hard) | profile | 250 / 180 / 100 |
| Inter-round transition ms | easy / normal / hard | 800 / 400 / 150 |

Difficulty resolution: `src/game/difficulty.py` + `.env` `EASY_*`, `NORMAL_*`, `HARD_*` overrides.

## BGM and rhythm status

| Feature | Status |
|---------|--------|
| Background music playback | **Implemented** (`AudioManager`, settings toggles); file path defaults to `assets/music/witch_doctor.mp3` |
| Bundled commercial track | **Not shipped** — user must supply a lawful audio file ([`assets/music/README.md`](../assets/music/README.md)) |
| Beat detection from MP3 | **Limited** — prefer `MUSIC_BPM` manual BPM when decoder/tempo extraction unavailable |
| Rhythm mode | **Implemented** — beat-aligned round durations when `ENABLE_RHYTHM_MODE` and a timeline resolve (`src/game/rhythm_mode.py`) |
| Music sync UI | Starts on game begin when enabled in settings |

## Capture status

- Continuous capture pipeline with deduplication and moment selection (`src/capture/`).
- Consent gates unchanged; captures feed Phase 3 PDF templates when enabled.
- Overlay exclusion default remains off for clean reaction frames.

## PDF status

- Existing ReportLab A4 templates (photobooth, reaction sequence, contact sheet) remain the supported export path.
- v1.1 wires improved session metadata and capture picks where continuous capture is on; no new cloud or print service dependencies.

## Honest gaps

- **No fabricated accuracy %** for live faces — only synthetic blendshape benchmarks and prior Phase 7 microbenchmarks apply.
- **Sad on subtle real faces** may still fail Hard (0.90 match) without calibration; use Easy/Normal or AI Testing Dashboard baseline capture.
- **Windows build / hardware UAT** still pending from v1.0.0 RC status.
- **BGM file** must be user-supplied; repo does not include copyrighted recordings.
- **Rhythm without BPM or music file** falls back to fixed difficulty timings unless `RHYTHM_MODE_DEFAULT` supplies manual 120 BPM.

## Launch commands

```bash
cd ~/4FUN/Reaction_Paper
source .venv/bin/activate
python main.py
```

Headless test pass (developer workstation):

```bash
cd ~/4FUN/Reaction_Paper
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/ -q --tb=line
.venv/bin/ruff check src/ config/ tests/ scripts/
```

Health check (optional):

```bash
.venv/bin/python -m src.diagnostics.health_check
```

## Related docs

- [`V1_1_BASELINE_AI.md`](V1_1_BASELINE_AI.md) — pre-change Sad measurements
- [`AI_ARCHITECTURE.md`](AI_ARCHITECTURE.md) — detector pipeline overview
- [`CHANGELOG.md`](../CHANGELOG.md) — v1.1.0 release notes