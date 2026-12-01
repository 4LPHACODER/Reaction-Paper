# Benchmarks

The `scripts/benchmark.py` CLI writes JSON results under `benchmarks/results/`.

| Benchmark | Type | Description |
|-----------|------|-------------|
| `expression_classifier_loop` | **simulated** | Repeated blendshape scoring (no camera) |
| `track_association_loop` | **simulated** | IoU / association cost math |
| `reportlab_tiny_pdf` | **measured** | One-page PDF via ReportLab |

Webcam or live AI FPS is **not** fabricated here. Use in-app `PerformanceMonitor` when
`ENABLE_PERFORMANCE_MONITOR` is enabled for measured runtime sampling during play.

```bash
python scripts/benchmark.py --loops 5000
```