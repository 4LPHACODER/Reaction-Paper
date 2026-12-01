# Deployment Guide — Reaction Paper v1.0.0

## Overview

Reaction Paper ships as a **PyInstaller onedir** bundle (`dist/ReactionPaper/`). Linux packaging is validated on the developer Fedora workstation; Windows assets are **prepare-only** until built on `windows-latest` CI or a Windows host.

## Linux (Fedora / x86_64)

### Prerequisites (build machine)

- Python **3.11.x** (project venv — not Fedora 3.14 system Python)
- Build deps: see `README.md` (`gcc`, Mesa GL, Qt6 base, etc.)
- Face model: `python scripts/download_models.py` (bundled into `_internal/models/` when present at build time)

### Build

```bash
cd ~/4FUN/Reaction_Paper
bash scripts/setup.sh
source .venv/bin/activate
pip install -r requirements-dev.txt
bash scripts/build_linux.sh
```

Outputs:

- `dist/ReactionPaper/ReactionPaper` — main executable
- `dist/ReactionPaper-v1.0.0-linux-x86_64.tar.gz`
- `dist/SHA256SUMS.txt`

**SHA256 (current tarball):**

```text
7f941f5300b946a3e5c6bbeeaa277c71f4810f2e3c0b62b82a057e57bc166a7e  ReactionPaper-v1.0.0-linux-x86_64.tar.gz
```

*(Verify with `sha256sum -c dist/SHA256SUMS.txt` after download.)*

### Per-user install (no sudo)

```bash
bash packaging/linux/install.sh
```

Installs to:

- Binary wrapper: `~/.local/bin/ReactionPaper`
- Bundle: `~/.local/lib/reaction-paper/bundle/`
- Desktop entry: `~/.local/share/applications/reaction-paper.desktop`

Uninstall: `bash packaging/linux/uninstall.sh`

### Post-install checks

```bash
python scripts/verify_build.py
python scripts/health_check.py
# Optional hardware:
python scripts/health_check.py --camera
```

### Production configuration

Copy `.env.production.example` → `.env` or set `STORAGE_MODE=production` / `user_data` per `config/production.py`. XDG paths are remapped at `Settings.load()`.

## Windows

| Script | Purpose |
|--------|---------|
| `scripts/setup_windows.ps1` | Dev environment (stub on Linux) |
| `scripts/build_windows.ps1` | PyInstaller build (exits 2 on Linux by design) |
| `packaging/windows/installer_config.iss` | Inno Setup template |

**Status on Fedora host:** not built or tested. Use GitHub Actions `build-windows.yml` on tag/manual dispatch, or run the PowerShell scripts on Windows 10/11 with Python 3.11.

## CI artifacts

- `.github/workflows/ci.yml` — lint + offscreen pytest (Ubuntu)
- `.github/workflows/build-linux.yml` — Linux artifact
- `.github/workflows/build-windows.yml` — Windows artifact (unverified from this workstation)

## Troubleshooting deployment

See [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) and [`PACKAGING_STATUS.md`](PACKAGING_STATUS.md).