#!/usr/bin/env bash
# Build Reaction Paper Linux onedir bundle and release tarball.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "ERROR: scripts/build_linux.sh must run on Linux."
  exit 1
fi

if [[ ! -x "${PROJECT_ROOT}/.venv/bin/python" ]]; then
  echo "ERROR: .venv/bin/python not found. Run scripts/setup.sh first."
  exit 1
fi

# shellcheck disable=SC1091
source "${PROJECT_ROOT}/.venv/bin/activate"

APP_VERSION="$(python -c 'from src.core.version import __version__; print(__version__)')"
ARCH="$(uname -m)"
RELEASE_NAME="ReactionPaper-v${APP_VERSION}-linux-${ARCH}"

MODEL_PATH="${PROJECT_ROOT}/models/face_landmarker.task"
if [[ ! -f "${MODEL_PATH}" ]]; then
  echo "WARNING: ${MODEL_PATH} missing — attempting download..."
  python scripts/download_models.py || echo "WARNING: model download failed; continuing build."
fi

if ! python -c "import PyInstaller" 2>/dev/null; then
  echo "Installing pyinstaller from requirements-dev.txt..."
  python -m pip install -r requirements-dev.txt
fi

echo "Running tests (offscreen, no webcam)..."
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}"
export QT_QUICK_BACKEND="${QT_QUICK_BACKEND:-software}"
set +e
python -m pytest tests/ -q --tb=line -x
PYTEST_RC=$?
set -e
if [[ "${PYTEST_RC}" -ne 0 ]]; then
  echo "WARNING: pytest exited with ${PYTEST_RC}; continuing packaging anyway."
fi

echo "Building with PyInstaller..."
python -m PyInstaller --clean --noconfirm packaging/reaction_paper.spec

EXE_PATH="${PROJECT_ROOT}/dist/ReactionPaper/ReactionPaper"
if [[ ! -x "${EXE_PATH}" ]]; then
  echo "ERROR: Expected executable missing: ${EXE_PATH}"
  exit 1
fi

python scripts/verify_build.py

TARBALL="${PROJECT_ROOT}/dist/${RELEASE_NAME}.tar.gz"
rm -f "${TARBALL}"
tar -C "${PROJECT_ROOT}/dist" -czf "${TARBALL}" ReactionPaper

SUMS_FILE="${PROJECT_ROOT}/dist/SHA256SUMS.txt"
HASH="$(sha256sum "${TARBALL}" | awk '{print $1}')"
BASE="$(basename "${TARBALL}")"
if [[ -f "${SUMS_FILE}" ]]; then
  grep -v "^.*  ${BASE}$" "${SUMS_FILE}" > "${SUMS_FILE}.tmp" || true
  mv "${SUMS_FILE}.tmp" "${SUMS_FILE}"
fi
echo "${HASH}  ${BASE}" >> "${SUMS_FILE}"

echo
echo "Build complete:"
echo "  Bundle: dist/ReactionPaper/"
echo "  Archive: ${TARBALL}"
echo "  Checksum: dist/SHA256SUMS.txt"