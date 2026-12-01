# Background music assets

Place lawfully obtained audio files in this directory for optional in-game background music (BGM).

## Default track

The app looks for `witch_doctor.mp3` by default (`BACKGROUND_MUSIC_PATH=assets/music/witch_doctor.mp3`).  
**Do not commit copyrighted commercial recordings.** Use only files you have the right to use (licensed, royalty-free, or your own recordings).

## Setup

1. Obtain a legal copy of your chosen track (or use your own).
2. Save it as `witch_doctor.mp3` here, or pick another path in **Settings → Audio**.
3. Enable **Background music** in settings and ensure `ENABLE_BACKGROUND_MUSIC=true` in `.env` if you use env defaults.
4. Optional: `MUSIC_START_OFFSET_MS` skips into the track (milliseconds); default `0` plays from the start.

Rhythm mode can use `MUSIC_BPM` (manual BPM) when automatic beat detection is unavailable (e.g. MP3 without a decoder).