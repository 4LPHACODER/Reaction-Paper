#!/usr/bin/env bash
# Per-user install of Reaction Paper into ~/.local (no sudo).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGING_LINUX="$(cd "${SCRIPT_DIR}" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
DIST_DIR="${PROJECT_ROOT}/dist/ReactionPaper"

PREFIX="${HOME}/.local"
BIN_DIR="${PREFIX}/bin"
APP_DIR="${PREFIX}/lib/reaction-paper"
DESKTOP_DIR="${PREFIX}/share/applications"
ICON_DIR="${PREFIX}/share/icons/hicolor/scalable/apps"

if [[ ! -x "${DIST_DIR}/ReactionPaper" ]]; then
  echo "ERROR: Build output not found at ${DIST_DIR}/ReactionPaper"
  echo "Run scripts/build_linux.sh first."
  exit 1
fi

mkdir -p "${BIN_DIR}" "${APP_DIR}" "${DESKTOP_DIR}" "${ICON_DIR}"

rm -rf "${APP_DIR}"
cp -a "${DIST_DIR}" "${APP_DIR}/bundle"

cat > "${BIN_DIR}/ReactionPaper" <<EOF
#!/usr/bin/env bash
exec "${APP_DIR}/bundle/ReactionPaper" "\$@"
EOF
chmod +x "${BIN_DIR}/ReactionPaper"

if [[ -f "${PROJECT_ROOT}/assets/branding/app_icon.svg" ]]; then
  cp "${PROJECT_ROOT}/assets/branding/app_icon.svg" "${ICON_DIR}/reaction-paper.svg"
fi

sed "s|^Exec=.*|Exec=${BIN_DIR}/ReactionPaper|" \
  "${PACKAGING_LINUX}/reaction-paper.desktop" > "${DESKTOP_DIR}/reaction-paper.desktop"

echo "Installed Reaction Paper to ${APP_DIR}"
echo "Launcher: ${DESKTOP_DIR}/reaction-paper.desktop"
echo "Command: ReactionPaper (ensure ${BIN_DIR} is on PATH)"