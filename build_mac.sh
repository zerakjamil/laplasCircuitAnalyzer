#!/usr/bin/env bash
set -euo pipefail

echo "============================================="
echo "Building LaplaceCircuit.app for macOS"
echo "============================================="

# Prefer Python 3.12/3.11 for best SciPy wheel availability.
if command -v python3.12 >/dev/null 2>&1; then
  PY_BIN="$(command -v python3.12)"
elif command -v python3.11 >/dev/null 2>&1; then
  PY_BIN="$(command -v python3.11)"
else
  PY_BIN="$(command -v python3)"
fi

echo "Using Python: ${PY_BIN}"
"${PY_BIN}" --version

if [[ -d .venv-mac ]]; then
  rm -rf .venv-mac
fi

"${PY_BIN}" -m venv .venv-mac
source .venv-mac/bin/activate

python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt pyinstaller

if [[ ! -f assets/icon.png ]]; then
  echo "Missing required icon source: assets/icon.png"
  exit 1
fi

echo "Generating assets/icon.icns from assets/icon.png..."
ICONSET_DIR="assets/icon.iconset"
rm -rf "${ICONSET_DIR}"
mkdir -p "${ICONSET_DIR}"

sips -z 16 16 assets/icon.png --out "${ICONSET_DIR}/icon_16x16.png" >/dev/null
sips -z 32 32 assets/icon.png --out "${ICONSET_DIR}/icon_16x16@2x.png" >/dev/null
sips -z 32 32 assets/icon.png --out "${ICONSET_DIR}/icon_32x32.png" >/dev/null
sips -z 64 64 assets/icon.png --out "${ICONSET_DIR}/icon_32x32@2x.png" >/dev/null
sips -z 128 128 assets/icon.png --out "${ICONSET_DIR}/icon_128x128.png" >/dev/null
sips -z 256 256 assets/icon.png --out "${ICONSET_DIR}/icon_128x128@2x.png" >/dev/null
sips -z 256 256 assets/icon.png --out "${ICONSET_DIR}/icon_256x256.png" >/dev/null
sips -z 512 512 assets/icon.png --out "${ICONSET_DIR}/icon_256x256@2x.png" >/dev/null
sips -z 512 512 assets/icon.png --out "${ICONSET_DIR}/icon_512x512.png" >/dev/null
sips -z 1024 1024 assets/icon.png --out "${ICONSET_DIR}/icon_512x512@2x.png" >/dev/null

iconutil -c icns "${ICONSET_DIR}" -o assets/icon.icns
rm -rf "${ICONSET_DIR}"

pyinstaller --noconfirm --clean --windowed --name "LaplaceCircuit" \
  --osx-bundle-identifier "com.erbilpolytechnic.laplacecircuit" \
  --icon "assets/icon.icns" \
  --add-data "assets/icon.png:assets" \
  --hidden-import=scipy.signal \
  --hidden-import=scipy.special \
  --hidden-import=scipy.linalg \
  --hidden-import=scipy.integrate \
  --hidden-import=scipy.fft \
  --hidden-import=matplotlib.backends.backend_qt5agg \
  --hidden-import=PyQt5.QtCore \
  --hidden-import=PyQt5.QtGui \
  --hidden-import=PyQt5.QtWidgets \
  main.py

# Fix common macOS metadata issue and ensure ad-hoc signing for local testing.
xattr -cr "dist/LaplaceCircuit.app" || true
codesign --force --deep --sign - "dist/LaplaceCircuit.app" || true

echo
echo "Build complete: dist/LaplaceCircuit.app"
echo "Open it with: open dist/LaplaceCircuit.app"
