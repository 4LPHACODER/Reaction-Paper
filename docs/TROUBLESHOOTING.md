# Troubleshooting — Reaction Paper v1.0.0

## Application will not start

| Symptom | Things to try |
|---------|----------------|
| Wrong Python version | Use 3.11: `export PYTHON_BIN=$HOME/.local/bin/python3.11` and re-run `scripts/setup.sh` |
| Qt platform errors | `export QT_QPA_PLATFORM=xcb` (or `wayland` on Wayland sessions) |
| Missing PySide6 | `pip install -r requirements.txt` inside `.venv` |
| Exit abort: `none_dealloc` / `Aborted` after clean exit | Requires **PySide6 ≥ 6.12.1** (not 6.12.0) on Python 3.11 — reinstall: `pip install -r requirements.txt` |
| Frozen bundle fails on clean PC | Install Mesa GL / `libxcb`; see Fedora packages in `README.md` |

Run diagnostics:

```bash
python scripts/health_check.py
```

## Webcam / camera

| Symptom | Things to try |
|---------|----------------|
| No camera | Close Zoom/Teams/browser tabs using the camera |
| Wrong device | Set `CAMERA_INDEX=1` in `.env` |
| Permission denied | Check PipeWire/Portal permissions on Fedora |
| Disconnect mid-game | App emits error; restart camera from setup or relaunch |

Health check with camera: `python scripts/health_check.py --camera`

## Face model / AI

| Symptom | Things to try |
|---------|----------------|
| Model missing | `python scripts/download_models.py` |
| Low scores / false negatives | Try **Easy** difficulty; tune thresholds in `.env` (see `.env.example`) |
| Multiplayer wrong seat | Re-run calibration; manual seat assignment |

## Gameplay / scoring

| Symptom | Things to try |
|---------|----------------|
| Expression not registering | Ensure face is lit and centered; hold expression ~hold duration |
| Hard mode too strict | Lower `HARD_MATCH_THRESHOLD` or use Normal |
| Streak resets | Expected on timeout or failed validation |

## PDF / reports

| Symptom | Things to try |
|---------|----------------|
| PDF not generated | Enable `ENABLE_PDF_EXPORT` / `PDF_AFTER_GAME` in settings |
| Images missing in PDF | Enable capture consent before the session |
| Preview blank | Fallback: open file from `storage/reports/` in a PDF viewer |
| Print fails | **Not fully UAT-tested** — use Save As and print from system viewer |

## Multiplayer

| Symptom | Things to try |
|---------|----------------|
| Too many/few faces | Max players 2–4; all players visible in frame |
| Overlapping faces | Separate slightly; increase distance in calibration |
| Reports missing | Confirm active session matches worker session (async queue) |

## Packaging (Linux)

| Symptom | Things to try |
|---------|----------------|
| `install.sh` errors | Build first: `bash scripts/build_linux.sh` |
| Wayland warnings from PyInstaller | Known Qt plugin warnings; test on target desktop |
| Verify bundle | `python scripts/verify_build.py` |

## Logs

Application logs rotate under project `logs/` (dev) or configured user data path (production). Increase verbosity via settings / `LOG_LEVEL` if documented in `.env.example`.

## Still stuck?

1. Confirm **280** tests pass: `QT_QPA_PLATFORM=offscreen pytest tests/ -q`
2. Review [`TEST_REPORT.md`](TEST_REPORT.md) for known gaps (webcam UAT, Windows, print).
3. File an issue with OS version, install method (source vs tarball), and `health_check` output.