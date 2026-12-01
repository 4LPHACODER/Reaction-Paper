# Packaging status

Last updated: 2026-12-02 (v1.2.0)

## Readiness

**WINDOWS BUILD CONFIGURATION READY — EXECUTION REQUIRED**

Fedora/Linux cannot produce a native Windows PE `.exe`. Use a Windows 10/11 host or GitHub Actions `windows-latest`.

## Windows (`windows_build/`)

| Item | Status |
|------|--------|
| `windows_build/` tree (specs, scripts, hooks, installer, docs) | **Created** |
| `setup.ps1` / `build.ps1` / `build.bat` | **Created** (Windows-only; exit 2 on Linux) |
| Onedir / onefile / debug PyInstaller specs | **Created** |
| `%LOCALAPPDATA%\ReactionPaper` storage | **Implemented** in `resource_manager` |
| Camera `msmf` / `dshow` | **Implemented** |
| `--self-test` | **Implemented** in `main.py` |
| GitHub Actions `build-windows.yml` | **Updated** (`workflow_dispatch` inputs) |
| Real `.exe` / SHA256 from this Fedora host | **N/A — not produced** |
| Physical Windows webcam UAT | **NOT TESTED** |

### `.exe` output folder

`windows_build/dist/onedir/ReactionPaper/` — see [`windows_build/NEXT_STEPS.md`](../windows_build/NEXT_STEPS.md).

### Commands (Windows)

```powershell
.\windows_build\setup.ps1
.\windows_build\build.ps1 -Mode Onedir
```

Legacy wrappers: `scripts/setup_windows.ps1`, `scripts/build_windows.ps1` forward to `windows_build/`.

## Linux

| Item | Status |
|------|--------|
| `packaging/reaction_paper.spec` | OK (shared historical onedir) |
| `scripts/build_linux.sh` | OK |

## Music policy

Default Windows packaging **excludes** commercial Witch Doctor MP3 (`RP_EXCLUDE_MUSIC=1`). User-import into `%LOCALAPPDATA%\ReactionPaper\music\`.
