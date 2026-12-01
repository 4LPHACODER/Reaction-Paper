"""Build beat timelines from manual BPM or simple wav onset heuristics."""

from __future__ import annotations

from pathlib import Path

from src.audio.beat_timeline import BeatTimeline

_DEFAULT_DURATION_MS = 180_000
_MAX_BEATS = 4096


def manual_bpm_timeline(
    bpm: float,
    *,
    offset_ms: int = 0,
    duration_ms: int = _DEFAULT_DURATION_MS,
) -> BeatTimeline | None:
    if bpm <= 0 or duration_ms <= 0:
        return None
    interval = 60_000.0 / bpm
    beats: list[int] = []
    t = float(offset_ms)
    while t < duration_ms and len(beats) < _MAX_BEATS:
        beats.append(int(round(t)))
        t += interval
    if not beats:
        return None
    return BeatTimeline(bpm=bpm, beat_times_ms=tuple(beats), offset_ms=offset_ms, source="manual")


def timeline_from_audio_file(
    path: Path,
    *,
    bpm: float | None = None,
    offset_ms: int = 0,
) -> BeatTimeline | None:
    """Return a manual BPM timeline, or attempt a lightweight wav energy onset."""
    if bpm is not None and bpm > 0:
        return manual_bpm_timeline(bpm, offset_ms=offset_ms)

    suffix = path.suffix.lower()
    if suffix == ".wav":
        detected = _try_wav_onset_bpm(path)
        if detected is not None:
            tl = manual_bpm_timeline(detected, offset_ms=offset_ms)
            if tl is not None:
                return BeatTimeline(
                    bpm=tl.bpm,
                    beat_times_ms=tl.beat_times_ms,
                    offset_ms=tl.offset_ms,
                    source="wav_onset",
                )
    return None


def _try_wav_onset_bpm(path: Path) -> float | None:
    try:
        import wave

        import numpy as np
    except ImportError:
        return None
    if not path.is_file():
        return None
    try:
        with wave.open(str(path), "rb") as wf:
            rate = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
    except (OSError, wave.Error):
        return None
    if rate <= 0 or not frames:
        return None
    try:
        samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
    except ValueError:
        return None
    if samples.size < rate:
        return None
    window = max(1, rate // 20)
    n_frames = samples.size // window
    if n_frames < 8:
        return None
    trimmed = samples[: n_frames * window].reshape(n_frames, window)
    energy = np.mean(trimmed * trimmed, axis=1)
    if energy.size < 8:
        return None
    diff = np.diff(energy, prepend=energy[0])
    thresh = float(np.median(diff) + np.std(diff))
    peaks = np.where(diff > thresh)[0]
    if peaks.size < 4:
        return None
    intervals = np.diff(peaks) / float(rate)
    intervals = intervals[(intervals > 0.2) & (intervals < 2.0)]
    if intervals.size == 0:
        return None
    period = float(np.median(intervals))
    if period <= 0:
        return None
    return 60.0 / period