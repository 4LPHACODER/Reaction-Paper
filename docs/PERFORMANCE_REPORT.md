# Performance Report — Reaction Paper v1.0.0 (Phase 7)

**Generated:** 2026-12-01

This document cites **measured** results where available. **Webcam FPS is not reported** — no live capture benchmark was run on this pass.

## Benchmark artifact

Latest run: [`benchmarks/results/bench_20261201T132626.json`](../benchmarks/results/bench_20261201T132626.json)

| Field | Value |
|-------|--------|
| Timestamp (UTC) | 2026-12-01T13:26:25.866969+00:00 |
| App version | 1.0.0 |
| Platform | Linux 6.19.10-300.fc44.x86_64, x86_64, 4 CPUs |
| RSS (approx.) | 108.05 MB at benchmark start |

### Benchmark rows

| Label | Kind | Result |
|-------|------|--------|
| `expression_classifier_loop` | **simulated** | 5000 iterations in 0.5309 s → **9417.19 ops/s** |
| `track_association_loop` | **simulated** | 5000 iterations in 0.0792 s → **63095.42 ops/s** |
| `reportlab_tiny_pdf` | **measured** | 0.0069 s, 1380 bytes written |

JSON notes: *"Webcam FPS is not measured here; classifier/association loops are simulated."*

## Runtime design bounds (not timed here)

| Mechanism | Bound | Source |
|-----------|-------|--------|
| Confetti particles | ≤ 80 (default; configurable `max_particles`) | `src/ui/animations/confetti.py` |
| PDF report queue | Max **2** pending jobs; oldest dropped | `ReportWorker._QUEUE_MAX` |
| Camera frame buffer | Latest frame only (`_latest_frame` overwrite) | `src/ui/camera_worker.py` |
| AI processing rate | Configurable min/max FPS + stale result drop | `Settings` Phase 7 fields |
| Log rotation | 2 MB × backup count | `src/core/constants.py` |

## Automated performance-related tests

- `tests/performance/test_bounded_resources.py` — asserts confetti cap, queue length, and latest-frame semantics.
- Expression hysteresis / adaptive FPS — covered by settings and unit tests; **not** profiled under real camera load.

## How to reproduce microbenchmarks

```bash
source .venv/bin/activate
python scripts/benchmark.py --out benchmarks/results/
```

## Gaps

- No end-to-end FPS or latency under live MediaPipe + OpenCV capture.
- No memory leak audit over long sessions.
- PyInstaller bundle size and cold-start time not benchmarked in CI on Fedora.