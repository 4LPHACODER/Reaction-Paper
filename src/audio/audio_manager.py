"""Play UI sound effects and optional background music with safe fallbacks."""

from __future__ import annotations

import time
from pathlib import Path
from typing import TYPE_CHECKING

from src.audio.sfx_map import SFX_FILES

if TYPE_CHECKING:
    from config.settings import Settings

_INCORRECT_DEBOUNCE_S = 0.4

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QSoundEffect
except ImportError:  # pragma: no cover
    QSoundEffect = None  # type: ignore[misc, assignment]
    QMediaPlayer = None  # type: ignore[misc, assignment]
    QAudioOutput = None  # type: ignore[misc, assignment]


class AudioManager:
    """Loads SFX/Music from configured asset dirs; never raises on play failure."""

    def __init__(
        self,
        *,
        sound_dir: Path,
        enable_sound: bool = False,
        enable_sound_effects: bool = True,
        enable_background_music: bool = False,
        master_volume: float = 0.7,
        sfx_volume: float = 0.8,
        music_volume: float = 0.85,
        music_loop: bool = True,
        music_start_offset_ms: int = 0,
        incorrect_debounce_s: float = _INCORRECT_DEBOUNCE_S,
        qt_parent: object | None = None,
    ) -> None:
        self._sound_dir = sound_dir
        self._enable_sound = enable_sound
        self._enable_sound_effects = enable_sound_effects
        self._enable_bgm = enable_background_music
        self._muted = False
        self._master_volume = _clamp_unit(master_volume)
        self._sfx_volume = _clamp_unit(sfx_volume)
        self._music_volume = _clamp_unit(music_volume)
        self._music_loop = music_loop
        self._music_start_offset_ms = max(0, int(music_start_offset_ms))
        self._incorrect_debounce_s = max(0.0, incorrect_debounce_s)
        self._qt_parent = qt_parent
        self._last_incorrect_at: float | None = None
        self._multimedia_ok = QSoundEffect is not None
        self._effects: dict[str, object] = {}
        self._music_playing = False
        self._music_path: Path | None = None
        self._player: object | None = None
        self._audio_output: object | None = None
        self._pending_music_offset_ms: int | None = None
        self._seek_signals_connected = False
        self._preload_effects()
        self._init_music_player()

    @classmethod
    def from_settings(cls, settings: Settings, *, qt_parent: object | None = None) -> AudioManager:
        enable = bool(
            getattr(settings, "enable_sound", False) or getattr(settings, "enable_audio", False)
        )
        music_path = getattr(settings, "background_music_path", None)
        resolved_music = Path(music_path) if music_path is not None else None
        if resolved_music is not None and not resolved_music.is_absolute():
            root = getattr(settings, "project_root", None)
            if root is not None:
                resolved_music = Path(root) / resolved_music
        return cls(
            sound_dir=Path(settings.sound_asset_dir),
            enable_sound=enable,
            enable_sound_effects=bool(getattr(settings, "enable_sound_effects", True)),
            enable_background_music=bool(getattr(settings, "enable_background_music", False)),
            master_volume=float(getattr(settings, "master_volume", 0.7)),
            sfx_volume=float(getattr(settings, "sfx_volume", 0.8)),
            music_volume=float(getattr(settings, "music_volume", 0.85)),
            music_loop=bool(getattr(settings, "music_loop", True)),
            music_start_offset_ms=int(getattr(settings, "music_start_offset_ms", 0)),
            qt_parent=qt_parent,
        )

    @property
    def muted(self) -> bool:
        return self._muted

    @property
    def music_available(self) -> bool:
        return self._player is not None

    @property
    def music_playing(self) -> bool:
        return bool(self._music_playing)

    @property
    def music_track_name(self) -> str:
        if self._music_path is None:
            return "No track"
        return self._music_path.stem.replace("_", " ").title()

    def music_position_ms(self) -> int:
        """Current media position in ms; 0 when unavailable. Never drives game state."""
        if self._player is None or QMediaPlayer is None:
            return 0
        try:
            if isinstance(self._player, QMediaPlayer):
                return max(0, int(self._player.position()))
        except Exception:
            return 0
        return 0

    def music_duration_ms(self) -> int:
        """Media duration in ms; 0 when unknown. Never drives game state."""
        if self._player is None or QMediaPlayer is None:
            return 0
        try:
            if isinstance(self._player, QMediaPlayer):
                return max(0, int(self._player.duration()))
        except Exception:
            return 0
        return 0

    def set_muted(self, muted: bool) -> None:
        self._muted = muted
        if muted:
            self.pause_music()

    def set_master_volume(self, volume: float) -> None:
        self._master_volume = _clamp_unit(volume)
        self._apply_volumes()

    def set_sfx_volume(self, volume: float) -> None:
        self._sfx_volume = _clamp_unit(volume)
        self._apply_volumes()

    def set_music_volume(self, volume: float) -> None:
        self._music_volume = _clamp_unit(volume)
        self._apply_music_volume()

    def play(self, sfx_name: str) -> None:
        if not self._should_play_sfx():
            return
        if sfx_name == "incorrect" and self._is_incorrect_debounced():
            return
        if sfx_name == "incorrect":
            self._last_incorrect_at = time.monotonic()

        rel = SFX_FILES.get(sfx_name)
        if rel is None:
            return
        path = self._sound_dir / rel
        if not path.is_file():
            return

        if not self._multimedia_ok or QSoundEffect is None:
            return

        effect = self._effects.get(sfx_name)
        if effect is None:
            created = _safe_sound_effect(path, parent=self._qt_parent)
            if created is None:
                return
            self._effects[sfx_name] = created
            effect = created

        try:
            qeffect = effect
            if not isinstance(qeffect, QSoundEffect):
                return
            qeffect.setVolume(self._effective_sfx_volume())
            qeffect.play()
        except Exception:
            return

    def play_music(self, path: Path | str | None = None) -> bool:
        """Start BGM from ``path`` or the last resolved track; returns False when unavailable."""
        if not self._enable_bgm or self._muted:
            return False
        if QMediaPlayer is None or QAudioOutput is None or self._player is None:
            return False

        track = Path(path) if path is not None else self._music_path
        if track is None or not track.is_file():
            return False

        player = self._player
        assert isinstance(player, QMediaPlayer)
        try:
            from PySide6.QtCore import QUrl

            # Seek only after media is loaded/seekable — setPosition right after
            # setSource is ignored for many formats (including MP3).
            self._pending_music_offset_ms = (
                self._music_start_offset_ms if self._music_start_offset_ms > 0 else None
            )
            player.setSource(QUrl.fromLocalFile(str(track.resolve())))
            player.play()
            self._try_apply_pending_music_offset()
            self._music_path = track
            self._music_playing = True
            return True
        except Exception:
            self._pending_music_offset_ms = None
            self._music_playing = False
            return False

    def pause_music(self) -> None:
        if self._player is None:
            return
        try:
            if isinstance(self._player, QMediaPlayer):
                self._player.pause()
        except Exception:
            return

    def resume_music(self) -> None:
        if not self._enable_bgm or self._muted:
            return
        if self._player is None:
            return
        try:
            if isinstance(self._player, QMediaPlayer):
                self._player.play()
                self._music_playing = True
        except Exception:
            return

    def stop_music(self) -> None:
        self._pending_music_offset_ms = None
        if self._player is None:
            self._music_playing = False
            return
        try:
            if isinstance(self._player, QMediaPlayer):
                self._player.stop()
        except Exception:
            pass
        self._music_playing = False

    def shutdown(self) -> None:
        """Stop playback and dispose Qt multimedia objects while Qt is still alive."""
        self.stop_music()
        self._disconnect_seek_signals()
        if QSoundEffect is not None:
            for effect in list(self._effects.values()):
                try:
                    if isinstance(effect, QSoundEffect):
                        effect.stop()
                        effect.setSource(_empty_qurl())
                        effect.deleteLater()
                except Exception:
                    pass
        self._effects.clear()
        if self._player is not None:
            try:
                if QMediaPlayer is not None and isinstance(self._player, QMediaPlayer):
                    self._player.setSource(_empty_qurl())
                    self._player.deleteLater()
            except Exception:
                pass
        if self._audio_output is not None:
            try:
                if QAudioOutput is not None and isinstance(self._audio_output, QAudioOutput):
                    self._audio_output.deleteLater()
            except Exception:
                pass
        self._player = None
        self._audio_output = None
        self._pending_music_offset_ms = None
        self._seek_signals_connected = False
        self._music_playing = False

    def _disconnect_seek_signals(self) -> None:
        if not self._seek_signals_connected or self._player is None:
            self._seek_signals_connected = False
            return
        player = self._player
        try:
            if QMediaPlayer is not None and isinstance(player, QMediaPlayer):
                player.mediaStatusChanged.disconnect(self._on_music_media_status)  # type: ignore[attr-defined]
                player.seekableChanged.disconnect(self._on_music_seekable_changed)  # type: ignore[attr-defined]
        except Exception:
            pass
        self._seek_signals_connected = False

    def _should_play_sfx(self) -> bool:
        if self._muted:
            return False
        if not self._enable_sound:
            return False
        return self._enable_sound_effects

    def _is_incorrect_debounced(self) -> bool:
        if self._last_incorrect_at is None:
            return False
        return (time.monotonic() - self._last_incorrect_at) < self._incorrect_debounce_s

    def _effective_sfx_volume(self) -> float:
        return _clamp_unit(self._master_volume * self._sfx_volume)

    def _effective_music_volume(self) -> float:
        return _clamp_unit(self._master_volume * self._music_volume)

    def _init_music_player(self) -> None:
        if QMediaPlayer is None or QAudioOutput is None:
            return
        try:
            output = QAudioOutput(self._qt_parent) if self._qt_parent is not None else QAudioOutput()
            player = QMediaPlayer(self._qt_parent) if self._qt_parent is not None else QMediaPlayer()
            player.setAudioOutput(output)
            if self._music_loop:
                player.setLoops(QMediaPlayer.Loops.Infinite)
            output.setVolume(self._effective_music_volume())
            self._player = player
            self._audio_output = output
            self._connect_seek_signals(player)
        except Exception:
            self._player = None
            self._audio_output = None

    def _connect_seek_signals(self, player: object) -> None:
        if self._seek_signals_connected or QMediaPlayer is None:
            return
        if not isinstance(player, QMediaPlayer):
            return
        try:
            player.mediaStatusChanged.connect(self._on_music_media_status)  # type: ignore[attr-defined]
            player.seekableChanged.connect(self._on_music_seekable_changed)  # type: ignore[attr-defined]
            self._seek_signals_connected = True
        except Exception:
            self._seek_signals_connected = False

    def _on_music_media_status(self, status: object) -> None:
        if QMediaPlayer is None:
            return
        try:
            if status in {
                QMediaPlayer.MediaStatus.LoadedMedia,
                QMediaPlayer.MediaStatus.BufferedMedia,
            }:
                self._try_apply_pending_music_offset()
        except Exception:
            return

    def _on_music_seekable_changed(self, seekable: bool) -> None:
        if seekable:
            self._try_apply_pending_music_offset()

    def _try_apply_pending_music_offset(self) -> bool:
        """Apply deferred start offset once the player can seek. Returns True when applied."""
        offset = self._pending_music_offset_ms
        if offset is None or offset <= 0:
            return False
        player = self._player
        if player is None:
            return False
        is_seekable = getattr(player, "isSeekable", None)
        set_position = getattr(player, "setPosition", None)
        if not callable(is_seekable) or not callable(set_position):
            return False
        try:
            if not is_seekable():
                return False
            set_position(int(offset))
            self._pending_music_offset_ms = None
            return True
        except Exception:
            return False

    def _apply_music_volume(self) -> None:
        if self._audio_output is None or QAudioOutput is None:
            return
        try:
            if isinstance(self._audio_output, QAudioOutput):
                self._audio_output.setVolume(self._effective_music_volume())
        except Exception:
            return

    def _preload_effects(self) -> None:
        if not self._multimedia_ok or QSoundEffect is None:
            return
        for name, rel in SFX_FILES.items():
            path = self._sound_dir / rel
            if not path.is_file():
                continue
            effect = _safe_sound_effect(path, parent=self._qt_parent)
            if effect is not None:
                effect.setVolume(self._effective_sfx_volume())
                self._effects[name] = effect

    def _apply_volumes(self) -> None:
        vol = self._effective_sfx_volume()
        if not self._multimedia_ok or QSoundEffect is None:
            return
        for effect in self._effects.values():
            try:
                if isinstance(effect, QSoundEffect):
                    effect.setVolume(vol)
            except Exception:
                continue
        self._apply_music_volume()


def _clamp_unit(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _path_to_qurl(path: Path):
    from PySide6.QtCore import QUrl

    return QUrl.fromLocalFile(str(path.resolve()))


def _empty_qurl():
    from PySide6.QtCore import QUrl

    return QUrl()


def _safe_sound_effect(path: Path, *, parent: object | None = None):
    if QSoundEffect is None:
        return None
    try:
        effect = QSoundEffect(parent) if parent is not None else QSoundEffect()
        effect.setSource(_path_to_qurl(path))
        if effect.status() == QSoundEffect.Status.Error:
            return None
        return effect
    except Exception:
        return None