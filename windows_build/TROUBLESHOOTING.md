# Windows troubleshooting

## Qt platform plugin

Error: `Could not find the Qt platform plugin "windows"`.

- Prefer the **onedir** build (entire folder).
- Do not move only `ReactionPaper.exe` out of the folder.
- Use the Debug build to see console diagnostics.

## Face Landmarker model

Message: *The Reaction Paper AI model could not be loaded.*

- Ensure `models/face_landmarker.task` existed at build time.
- Dev: `python scripts/download_models.py`
- Packaged: model should live under `_internal/models/`.

## Webcam

- Try Settings / env `CAMERA_BACKEND=msmf` or `dshow`.
- Close other apps using the camera.
- Windows Privacy → Camera → allow desktop apps.

## Audio

- Missing music does not block gameplay.
- Import a licensed MP3 into `%LOCALAPPDATA%\ReactionPaper\music\`.
- SFX use bundled WAVs under assets/sounds.

## SmartScreen / Defender

Unsigned builds may warn. Compare SHA-256 with `releases/SHA256SUMS.txt`. Do not disable OS security permanently.

## PDF / storage

Writable data goes to `%LOCALAPPDATA%\ReactionPaper\` (not Program Files, not `_MEIPASS`).

## Cross-compile from Fedora

Not supported. Use Windows or GitHub Actions. Scripts exit code `2` on non-Windows hosts.
