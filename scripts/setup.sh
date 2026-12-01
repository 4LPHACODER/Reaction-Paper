#!/usr/bin/env bash
# Reaction Paper — Fedora-compatible Phase 1 setup script
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "========================================"
echo " Reaction Paper — Phase 1 Setup"
echo "========================================"
echo "Project: $PROJECT_ROOT"

resolve_python() {
  local candidate
  for candidate in \
    "${PYTHON_BIN:-}" \
    "$HOME/.local/bin/python3.11" \
    "$(command -v python3.11 || true)" \
    "$(command -v python3 || true)"
  do
    if [[ -n "$candidate" && -x "$candidate" ]]; then
      echo "$candidate"
      return 0
    fi
  done
  return 1
}

PYTHON_BIN="$(resolve_python || true)"
if [[ -z "${PYTHON_BIN}" ]]; then
  echo "ERROR: Python 3.11 was not found."
  echo "On Fedora, install it with one of:"
  echo "  sudo dnf install python3.11 python3.11-devel"
  echo "  # or via uv:"
  echo "  uv python install 3.11"
  exit 1
fi

PY_VERSION="$("$PYTHON_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")')"
PY_MAJOR_MINOR="$("$PYTHON_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
echo "Using interpreter: $PYTHON_BIN ($PY_VERSION)"

if [[ "$PY_MAJOR_MINOR" != "3.11" ]]; then
  echo "ERROR: Reaction Paper Phase 1 requires Python 3.11.x"
  echo "Refusing to use $PYTHON_BIN"
  echo "Tip: export PYTHON_BIN=\$HOME/.local/bin/python3.11"
  exit 1
fi

if [[ -d .venv ]]; then
  VENV_PY_VERSION="$(.venv/bin/python -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || true)"
  if [[ "$VENV_PY_VERSION" == "3.11" ]]; then
    echo "Reusing existing compatible virtual environment (.venv)"
  else
    echo "Existing .venv is not Python 3.11 (found: ${VENV_PY_VERSION:-unknown}). Recreating..."
    rm -rf .venv
    "$PYTHON_BIN" -m venv .venv
  fi
else
  echo "Creating virtual environment (.venv)"
  "$PYTHON_BIN" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt

# Warn if both OpenCV packages somehow appear.
if python - <<'PY'
import importlib.util
print("opencv-python" if importlib.util.find_spec("cv2") else "missing")
PY
then
  if python -m pip show opencv-python >/dev/null 2>&1 && python -m pip show opencv-contrib-python >/dev/null 2>&1; then
    echo "WARNING: Both opencv-python and opencv-contrib-python are installed."
    echo "         Prefer only opencv-contrib-python (via mediapipe)."
  fi
fi

mkdir -p models assets/icons assets/fonts assets/images storage/logs

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example"
else
  echo ".env already exists — leaving it unchanged"
fi

echo "Downloading / verifying AI model..."
python scripts/download_models.py

echo "Verifying environment imports..."
python scripts/check_environment.py

echo
echo "Setup complete."
echo
echo "Start the application with:"
echo "  source .venv/bin/activate"
echo "  python main.py"
echo
echo "Optional Fedora packages (install manually if needed, do not run with sudo from this script):"
echo "  sudo dnf install gcc gcc-c++ mesa-libGL libxkbcommon libxcb qt6-qtbase"
echo "  # Webcam tooling (optional): v4l-utils"
echo
