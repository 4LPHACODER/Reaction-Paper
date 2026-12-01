#!/usr/bin/env bash
# Remove per-user Reaction Paper install; preserve user data unless --purge.
set -euo pipefail

PREFIX="${HOME}/.local"
BIN_WRAPPER="${PREFIX}/bin/ReactionPaper"
APP_DIR="${PREFIX}/lib/reaction-paper"
DESKTOP_FILE="${PREFIX}/share/applications/reaction-paper.desktop"
ICON_FILE="${PREFIX}/share/icons/hicolor/scalable/apps/reaction-paper.svg"

PURGE=0
CONFIRM=0

usage() {
  echo "Usage: $0 [--purge] [--yes]"
  echo "  --purge  Also delete XDG user data (~/.local/share/reaction-paper, etc.)"
  echo "  --yes    Skip interactive confirmation for --purge"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --purge) PURGE=1; shift ;;
    --yes) CONFIRM=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1"; usage; exit 1 ;;
  esac
done

rm -f "${BIN_WRAPPER}" "${DESKTOP_FILE}" "${ICON_FILE}"
rm -rf "${APP_DIR}"

echo "Removed application files from ~/.local."

if [[ "${PURGE}" -eq 1 ]]; then
  if [[ "${CONFIRM}" -ne 1 ]]; then
    read -r -p "Delete ALL Reaction Paper user data (captures, DB, settings)? [y/N] " ans
    case "${ans}" in
      y|Y|yes|YES) ;;
      *) echo "Aborted purge; application removed only."; exit 0 ;;
    esac
  fi
  rm -rf \
    "${HOME}/.local/share/reaction-paper" \
    "${HOME}/.config/reaction-paper" \
    "${HOME}/.cache/reaction-paper"
  echo "Purged user data directories."
else
  echo "User data preserved (use --purge to remove)."
fi