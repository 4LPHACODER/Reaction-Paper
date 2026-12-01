# v1.1.0 Baseline — Expression recognition (pre-change)

Measured on synthetic blendshape profiles (not live webcam claims). Date: 2026-12-01.

## Config snapshot

| Setting | Value |
|---------|-------|
| smile/sad/scream/angry classify thresholds | 0.60 / 0.35 / 0.65 / 0.55 |
| normal_match_threshold | 0.80 |
| hard_match_threshold | 0.90 |
| expression_smoothing_window | 5 |

## Sad weighted scores (legacy formula)

| Profile | sad_raw | Classifier label | vs match 0.80 |
|---------|---------|------------------|---------------|
| subtle_frown | 0.328 | NEUTRAL | reject (no label) |
| strong_frown | 0.544 | SAD | **INSUFFICIENT_SCORE** |
| brow_sad | 0.274 | NEUTRAL | reject |
| pout | 0.144 | NEUTRAL | reject (weights ignore pout) |
| neutral | 0.047 | NEUTRAL | OK |

## Root causes

1. Single weighted sum cannot represent Sad patterns B/C (brow / pout).
2. Even strong frown (~0.54) fails Normal/Hard **match_threshold** 0.80/0.90.
3. Validator requires `detected == target` before applying score gate — NEUTRAL kills hold.
4. Smoothing window 5 delays acceptance.

Inference latency: not re-measured on hardware in this baseline pass (see later PHASE notes).
