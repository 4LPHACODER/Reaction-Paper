#!/usr/bin/env python3
"""Offline expression classifier evaluation on synthetic fixtures (PRELIMINARY SYNTHETIC)."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import Settings  # noqa: E402
from src.ai.expression_classifier import ExpressionClassifier  # noqa: E402
from src.core.constants import AMBIGUITY_MARGIN  # noqa: E402
from src.core.enums import ExpressionLabel  # noqa: E402

FIXTURE_PATH = ROOT / "tests" / "fixtures" / "expression_samples.json"


def _thresholds_from_settings() -> dict[ExpressionLabel, float]:
    settings = Settings()
    return {
        ExpressionLabel.SMILE: settings.smile_threshold,
        ExpressionLabel.SAD: settings.sad_threshold,
        ExpressionLabel.SCREAM: settings.scream_threshold,
        ExpressionLabel.ANGRY: settings.angry_threshold,
    }


def _metrics(y_true: list[str], y_pred: list[str], labels: list[str]) -> dict:
    total = len(y_true)
    correct = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == p)
    accuracy = correct / total if total else 0.0

    confusion: dict[str, dict[str, int]] = {lbl: defaultdict(int) for lbl in labels}
    for t, p in zip(y_true, y_pred, strict=True):
        confusion[t][p] += 1

    per_label: dict[str, dict[str, float]] = {}
    for lbl in labels:
        tp = confusion[lbl][lbl]
        fp = sum(confusion[other][lbl] for other in labels if other != lbl)
        fn = sum(confusion[lbl][other] for other in labels if other != lbl)
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        per_label[lbl] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": sum(confusion[lbl].values()),
        }

    return {
        "accuracy": round(accuracy, 4),
        "total_samples": total,
        "per_label": per_label,
        "confusion_matrix": {k: dict(v) for k, v in confusion.items()},
    }


def main() -> int:
    if not FIXTURE_PATH.is_file():
        print(json.dumps({"error": f"missing fixture: {FIXTURE_PATH}"}))
        return 1

    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    samples = payload.get("samples", [])
    settings = Settings()
    classifier = ExpressionClassifier(
        _thresholds_from_settings(),
        enabled_expressions=settings.enabled_expressions,
        smoothing_window=1,
        ambiguity_margin=AMBIGUITY_MARGIN,
    )

    y_true: list[str] = []
    y_pred: list[str] = []
    labels = sorted({s.get("expected", "") for s in samples} | {"smile", "sad", "scream", "angry", "neutral", "unknown"})

    for sample in samples:
        expected = str(sample.get("expected", ""))
        blendshapes = sample.get("blendshapes") or {}
        outcome = classifier.classify(blendshapes, apply_smoothing=False)
        y_true.append(expected)
        y_pred.append(outcome.label.value)

    summary = {
        "dataset": "PRELIMINARY SYNTHETIC — not representative of real-world camera performance",
        "fixture": str(FIXTURE_PATH.relative_to(ROOT)),
        "classifier": "ExpressionClassifier (heuristic blendshape thresholds)",
        "metrics": _metrics(y_true, y_pred, labels),
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())