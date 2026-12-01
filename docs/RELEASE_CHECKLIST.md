# Release Checklist — v1.0.0 (Phase 7)

Use this list before tagging **1.0.0**. Only items verified on the Fedora developer workstation are checked.

## Version & docs

- [x] `src/core/version.py` → **1.0.0**
- [x] README, CHANGELOG, Phase 7 docs updated
- [x] Credits / about screen reference v1.0.0
- [ ] Store / marketplace metadata (N/A — desktop OSS)

## Quality gates

- [x] `QT_QPA_PLATFORM=offscreen pytest tests/` → **280 passed**
- [x] `ruff check` clean on `src`, `config`, `tests`
- [x] `pytest-cov` optional run → **~69%** `src/` coverage
- [x] `python scripts/health_check.py` — required checks **PASS**
- [ ] Live webcam regression UAT
- [ ] Long-session stability (30+ min)
- [ ] Print dialog UAT

## Security & legal

- [x] [`LICENSE`](../LICENSE) (MIT)
- [x] [`PRIVACY.md`](../PRIVACY.md) linked from README
- [x] [`SECURITY.md`](../SECURITY.md) linked from README
- [x] [`ASSET_LICENSES.md`](ASSET_LICENSES.md)

## Linux distribution

- [x] `bash scripts/build_linux.sh` produces `dist/ReactionPaper/`
- [x] Tarball `dist/ReactionPaper-v1.0.0-linux-x86_64.tar.gz`
- [x] `dist/SHA256SUMS.txt` published
- [x] `python scripts/verify_build.py` on bundle
- [ ] `packaging/linux/install.sh` on **clean** machine (no dev Qt)
- [ ] GitHub `build-linux` artifact smoke test (Ubuntu CI)

## Windows distribution

- [ ] `scripts/build_windows.ps1` on Windows host
- [ ] Inno Setup installer from `packaging/windows/installer_config.iss`
- [ ] GitHub `build-windows` artifact smoke test
- [ ] Code signing (if applicable)

## Hardware / UX

- [ ] Webcam calibration UAT (SP + MP)
- [ ] AI Testing Dashboard with live camera
- [ ] Multi-monitor / fullscreen on target DE
- [ ] Accessibility keyboard-only pass (beyond automated tests)

## Release decision

**Current status:** **RELEASE CANDIDATE — ADDITIONAL VERIFICATION REQUIRED**

Linux build artifacts and automated tests are ready; Windows builds and hardware UAT remain open.