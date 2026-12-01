#!/usr/bin/env python3
"""Synthetic microbenchmarks — no fabricated webcam FPS."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ai.detection_result import BoundingBox  # noqa: E402
from src.ai.expression_classifier import ExpressionClassifier  # noqa: E402
from src.ai.track_association import association_cost, bbox_iou  # noqa: E402
from src.core.enums import ExpressionLabel  # noqa: E402
from src.core.version import __version__  # noqa: E402
from src.diagnostics.system_information import collect_system_information  # noqa: E402


def _bench_classifier(loop_count: int) -> dict[str, object]:
    classifier = ExpressionClassifier(
        {
            ExpressionLabel.SMILE: 0.6,
            ExpressionLabel.SAD: 0.35,
            ExpressionLabel.SCREAM: 0.65,
            ExpressionLabel.ANGRY: 0.55,
        }
    )
    blendshapes = {
        "mouthSmileLeft": 0.7,
        "mouthSmileRight": 0.68,
        "mouthFrownLeft": 0.05,
        "mouthFrownRight": 0.04,
        "jawOpen": 0.02,
        "browDownLeft": 0.1,
    }
    start = time.perf_counter()
    last = None
    for _ in range(loop_count):
        last = classifier.classify(blendshapes)
    elapsed = time.perf_counter() - start
    return {
        "kind": "simulated",
        "label": "expression_classifier_loop",
        "iterations": loop_count,
        "seconds": round(elapsed, 4),
        "ops_per_sec": round(loop_count / elapsed, 2) if elapsed > 0 else None,
        "last_label": last.label.value if last is not None else None,
    }


def _bench_association(loop_count: int) -> dict[str, object]:
    a = BoundingBox(0.1, 0.2, 0.4, 0.6)
    b = BoundingBox(0.12, 0.22, 0.42, 0.62)
    start = time.perf_counter()
    iou_acc = 0.0
    cost_acc = 0.0
    for _ in range(loop_count):
        iou_acc += bbox_iou(a, b)
        cost_acc += association_cost(a, b)
    elapsed = time.perf_counter() - start
    return {
        "kind": "simulated",
        "label": "track_association_loop",
        "iterations": loop_count,
        "seconds": round(elapsed, 4),
        "ops_per_sec": round(loop_count / elapsed, 2) if elapsed > 0 else None,
        "iou_sample": round(iou_acc / loop_count, 4),
        "cost_sample": round(cost_acc / loop_count, 4),
    }


def _bench_pdf(tmp_root: Path) -> dict[str, object]:
    from reportlab.pdfgen.canvas import Canvas

    out = tmp_root / "micro_bench.pdf"
    start = time.perf_counter()
    canvas = Canvas(str(out))
    canvas.setFont("Helvetica", 12)
    canvas.drawString(72, 720, "Reaction Paper benchmark fixture")
    canvas.save()
    elapsed = time.perf_counter() - start
    return {
        "kind": "measured",
        "label": "reportlab_tiny_pdf",
        "seconds": round(elapsed, 4),
        "output_bytes": out.stat().st_size if out.is_file() else 0,
        "path": str(out),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Reaction Paper microbenchmarks")
    parser.add_argument("--loops", type=int, default=5000, help="Classifier / association iterations")
    args = parser.parse_args()

    results_dir = PROJECT_ROOT / "benchmarks" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "app_version": __version__,
        "system": collect_system_information(),
        "benchmarks": [
            _bench_classifier(args.loops),
            _bench_association(args.loops),
            _bench_pdf(results_dir),
        ],
        "notes": "Webcam FPS is not measured here; classifier/association loops are simulated.",
    }
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    out_path = results_dir / f"bench_{stamp}.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())