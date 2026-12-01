# Next steps — get `ReactionPaper.exe`

## Your `.exe` folder

**Primary (recommended):**

[`windows_build/dist/onedir/ReactionPaper/`](dist/onedir/ReactionPaper/)

After a Windows build this contains `ReactionPaper.exe` plus `_internal/`.

**Shareable ZIPs:**

[`windows_build/releases/`](releases/)

## You are on Fedora

Configs are ready; a real `.exe` is **not** built here. Use Path A or B.

### Path A — Windows PC

```powershell
.\windows_build\setup.ps1
.\windows_build\build.ps1 -Mode Onedir
```

Then open `windows_build\dist\onedir\ReactionPaper\ReactionPaper.exe`.

### Path B — GitHub Actions

1. Push the repo.
2. Actions → **Build Windows** → Run workflow (`onedir`).
3. Download artifact `reaction-paper-windows-releases`.
4. Extract and keep the whole `ReactionPaper` folder.

## After the build

```powershell
.\ReactionPaper.exe --self-test
```

- Play Hard × 12 with a webcam.
- Music: import a licensed file into `%LOCALAPPDATA%\ReactionPaper\music\` (not bundled by default).
- User data: `%LOCALAPPDATA%\ReactionPaper\`

See also [BUILD_GUIDE.md](BUILD_GUIDE.md) and [README.md](README.md).
