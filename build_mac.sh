#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

VERSION="$(cat VERSION | tr -d '[:space:]')"
echo "[KYBER Mac] Building KYBER.app v${VERSION}..."

if [ ! -d ".venv" ]; then
  echo "[KYBER Mac] Creating virtual environment..."
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 .venv
    uv pip install --python .venv/bin/python -r requirements-mac.txt pyinstaller
  else
    python3 -m venv .venv
    .venv/bin/pip install --upgrade pip
    .venv/bin/pip install -r requirements-mac.txt pyinstaller
  fi
elif ! .venv/bin/python -m PyInstaller --version >/dev/null 2>&1; then
  echo "[KYBER Mac] Installing PyInstaller..."
  if command -v uv >/dev/null 2>&1; then
    uv pip install --python .venv/bin/python pyinstaller
  else
    .venv/bin/pip install pyinstaller
  fi
fi

.venv/bin/pyinstaller KYBER.spec --noconfirm

APP_PATH="dist/KYBER.app"
PLIST_PATH="${APP_PATH}/Contents/Info.plist"

if [ ! -d "${APP_PATH}" ]; then
  echo "[KYBER Mac] ERROR: ${APP_PATH} was not created." >&2
  exit 1
fi

echo "[KYBER Mac] Verifying privacy usage descriptions in Info.plist..."
/usr/libexec/PlistBuddy -c "Print :NSMicrophoneUsageDescription" "${PLIST_PATH}"
/usr/libexec/PlistBuddy -c "Print :NSBluetoothAlwaysUsageDescription" "${PLIST_PATH}"

if [ "${1:-}" = "--dmg" ]; then
  DMG_PATH="dist/KYBER_Mac_${VERSION}.dmg"
  echo "[KYBER Mac] Packaging ${DMG_PATH}..."
  rm -f "${DMG_PATH}"
  hdiutil create -volname "KYBER" -srcfolder "${APP_PATH}" -ov -format UDZO "${DMG_PATH}"
  echo "[KYBER Mac] Created ${DMG_PATH}"
else
  echo "[KYBER Mac] Build complete: ${APP_PATH}"
  echo "[KYBER Mac] Pass --dmg to also create dist/KYBER_Mac_${VERSION}.dmg"
fi
