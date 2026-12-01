"""AudioManager headless-safe behavior tests."""

from __future__ import annotations

import time
from pathlib import Path

from src.audio.audio_manager import AudioManager


def test_play_missing_file_is_silent(tmp_path: Path) -> None:
    mgr = AudioManager(sound_dir=tmp_path, enable_sound=True)
    mgr.play("countdown_tick")
    mgr.play("nonexistent_key")


def test_play_unknown_name_no_raise() -> None:
    mgr = AudioManager(sound_dir=Path("/nonexistent"), enable_sound=True)
    mgr.play("unknown_sfx")


def test_mute_blocks_play() -> None:
    mgr = AudioManager(sound_dir=Path("/nonexistent"), enable_sound=True)
    mgr.set_muted(True)
    mgr.play("incorrect")


def test_enable_sound_false_is_noop(tmp_path: Path) -> None:
    mgr = AudioManager(sound_dir=tmp_path, enable_sound=False)
    mgr.play("go")


def test_debounce_incorrect_sfx() -> None:
    mgr = AudioManager(
        sound_dir=Path("/nonexistent"),
        enable_sound=True,
        incorrect_debounce_s=0.4,
    )
    mgr.play("incorrect")
    first = mgr._last_incorrect_at
    assert first is not None
    mgr.play("incorrect")
    assert mgr._last_incorrect_at == first
    time.sleep(0.41)
    mgr.play("incorrect")
    assert mgr._last_incorrect_at is not None
    assert mgr._last_incorrect_at > first


def test_play_nonexistent_relative_path_no_raise(tmp_path: Path) -> None:
    mgr = AudioManager(sound_dir=tmp_path / "empty", enable_sound=True)
    mgr.play("countdown_tick")
    mgr.play("incorrect")


def test_play_music_missing_file_soft_fail(tmp_path: Path) -> None:
    mgr = AudioManager(
        sound_dir=tmp_path,
        enable_sound=True,
        enable_background_music=True,
    )
    assert mgr.play_music(tmp_path / "missing_track.mp3") is False
    mgr.pause_music()
    mgr.resume_music()
    mgr.stop_music()


def test_pending_music_offset_applied_when_seekable(tmp_path: Path) -> None:
    """Deferred seek clears pending offset once a seekable player is available."""
    mgr = AudioManager(
        sound_dir=tmp_path,
        enable_sound=True,
        enable_background_music=True,
        music_start_offset_ms=25_000,
    )
    mgr._pending_music_offset_ms = 25_000  # noqa: SLF001
    mgr._player = None
    assert mgr._try_apply_pending_music_offset() is False  # noqa: SLF001
    assert mgr._pending_music_offset_ms == 25_000  # noqa: SLF001

    class _FakePlayer:
        def __init__(self) -> None:
            self.position: int | None = None
            self._seekable = False

        def isSeekable(self) -> bool:  # noqa: N802 — Qt API
            return self._seekable

        def setPosition(self, ms: int) -> None:  # noqa: N802 — Qt API
            self.position = ms

    fake = _FakePlayer()
    mgr._player = fake  # noqa: SLF001
    assert mgr._try_apply_pending_music_offset() is False  # noqa: SLF001
    assert mgr._pending_music_offset_ms == 25_000  # noqa: SLF001

    fake._seekable = True
    assert mgr._try_apply_pending_music_offset() is True  # noqa: SLF001
    assert fake.position == 25_000
    assert mgr._pending_music_offset_ms is None  # noqa: SLF001


def test_shutdown_clears_multimedia_refs(tmp_path: Path) -> None:
    mgr = AudioManager(
        sound_dir=tmp_path,
        enable_sound=True,
        enable_background_music=True,
    )
    mgr.shutdown()
    assert mgr._player is None  # noqa: SLF001
    assert mgr._audio_output is None  # noqa: SLF001
    assert mgr._effects == {}  # noqa: SLF001
    # Idempotent.
    mgr.shutdown()