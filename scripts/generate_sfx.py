#!/usr/bin/env python3
"""Generate short synthetic WAV SFX for Reaction Paper (original beeps)."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "assets" / "sounds"

SAMPLE_RATE = 22050


def _tone(
    freq: float,
    duration_s: float,
    *,
    volume: float = 0.35,
    fade_ms: float = 8.0,
) -> list[float]:
    n = int(SAMPLE_RATE * duration_s)
    fade_n = int(SAMPLE_RATE * fade_ms / 1000.0)
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        amp = volume * math.sin(2.0 * math.pi * freq * t)
        if i < fade_n:
            amp *= i / max(1, fade_n)
        if i > n - fade_n:
            amp *= (n - i) / max(1, fade_n)
        samples.append(amp)
    return samples


def _mix(*segments: list[float]) -> list[float]:
    out: list[float] = []
    for seg in segments:
        out.extend(seg)
    return out


def _write_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(frames)


def main() -> None:
    specs: dict[str, list[float]] = {
        "tick.wav": _tone(880, 0.06, volume=0.25),
        "go.wav": _mix(_tone(660, 0.08), _tone(990, 0.12, volume=0.4)),
        "correct.wav": _mix(
            _tone(523.25, 0.07),
            _tone(659.25, 0.07),
            _tone(783.99, 0.12, volume=0.45),
        ),
        "incorrect.wav": _tone(180, 0.22, volume=0.4),
        "combo.wav": _mix(
            _tone(880, 0.05),
            _tone(1100, 0.05),
            _tone(1320, 0.08, volume=0.4),
        ),
        "round_complete.wav": _mix(
            _tone(440, 0.1),
            _tone(554.37, 0.1),
            _tone(659.25, 0.14, volume=0.4),
        ),
        "victory.wav": _mix(
            _tone(523.25, 0.08),
            _tone(659.25, 0.08),
            _tone(783.99, 0.08),
            _tone(987.77, 0.16, volume=0.45),
        ),
        "click.wav": _tone(1200, 0.025, volume=0.2),
        "capture.wav": _mix(_tone(2000, 0.02, volume=0.15), _tone(400, 0.05, volume=0.25)),
    }
    for name, samples in specs.items():
        _write_wav(OUT_DIR / name, samples)
        print(f"wrote {OUT_DIR / name}")


if __name__ == "__main__":
    main()