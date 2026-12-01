# Windows build guide

## Requirements

- Windows 10/11 x64
- Python 3.11 x64 on PATH
- Internet for first-time pip + Face Landmarker download
- Optional: [Inno Setup 6](https://jrsoftware.org/isinfo.php) for the installer

## Commands

```powershell
# From repository root
.\windows_build\setup.ps1
.\windows_build\build.ps1 -Mode Onedir
.\windows_build\build.ps1 -Mode Onefile
.\windows_build\build.ps1 -Mode Debug
.\windows_build\build.ps1 -Mode All
.\windows_build\build.ps1 -Mode Onedir -Clean
.\windows_build\build.ps1 -Mode Onedir -SkipTests
.\windows_build\build.ps1 -Mode Onedir -CreateInstaller
.\windows_build\verify_build.ps1
.\windows_build\clean.ps1
```

Interactive menu: `windows_build\build.bat`

Legacy wrappers (still work):

```powershell
.\scripts\setup_windows.ps1
.\scripts\build_windows.ps1
```

## Self-test

```powershell
.\windows_build\dist\onedir\ReactionPaper\ReactionPaper.exe --self-test
```

## Onefile caveats

Onedir is recommended. Onefile extracts to a temp folder at startup; MediaPipe/Qt plugins may fail on some hosts. Prefer onedir for releases if onefile smoke tests fail.

## GitHub Actions

1. Actions → **Build Windows** → Run workflow
2. Choose `onedir` / `onefile` / `all`
3. Download the `reaction-paper-windows-releases` artifact

Installer creation on GHA is skipped unless Inno Setup is available on the runner (`create_installer=true` may exit with a clear skip/error).
