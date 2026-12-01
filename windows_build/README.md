# Reaction Paper — Windows build

Package Reaction Paper as a standalone Windows x86_64 desktop app using PyInstaller.

**Status on Fedora/Linux:** configuration only. A real `.exe` must be built on Windows 10/11 or GitHub Actions `windows-latest`.

## Where the `.exe` goes

**Folder for the Windows app:** [`dist/onedir/ReactionPaper/`](dist/onedir/ReactionPaper/)

Step-by-step next actions: [`NEXT_STEPS.md`](NEXT_STEPS.md).

## Quick start (Windows)

```powershell
.\windows_build\setup.ps1
.\windows_build\build.ps1 -Mode Onedir
```

Or double-click `windows_build\build.bat` for the interactive menu.

## Outputs

| Mode | Location |
| --- | --- |
| Onedir (recommended) | `windows_build/dist/onedir/ReactionPaper/ReactionPaper.exe` |
| Onefile (best-effort) | `windows_build/dist/onefile/ReactionPaper.exe` |
| Debug (console) | `windows_build/dist/debug/ReactionPaper_Debug/` |
| Releases / checksums | `windows_build/releases/` |

Keep the entire onedir folder together — do not copy only the `.exe`.

## GitHub Actions

Workflow: `.github/workflows/build-windows.yml` (`workflow_dispatch`).

## Music

Witch Doctor / commercial tracks are **not** bundled by default. Import a licensed file into `%LOCALAPPDATA%\ReactionPaper\music\` or set `BACKGROUND_MUSIC_PATH`. Gameplay continues with fixed-duration rounds if music is missing.

## User data

Packaged builds store captures, PDFs, history, and logs under:

`%LOCALAPPDATA%\ReactionPaper\`

## Unsigned binaries

Builds are unsigned unless you add a signing step. Verify downloads with `SHA256SUMS.txt`.

See `BUILD_GUIDE.md`, `TROUBLESHOOTING.md`, and `RELEASE_CHECKLIST.md`.
