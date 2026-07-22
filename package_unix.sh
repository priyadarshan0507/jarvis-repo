#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -x "venv/bin/python" ]; then
  echo "❌ Virtual environment not found. Run setup_unix.sh first."
  exit 1
fi

"$SCRIPT_DIR/venv/bin/python" -m pip install --upgrade pyinstaller

echo "✅ PyInstaller installed"

echo "Packaging MARK XXXIX..."
"$SCRIPT_DIR/venv/bin/python" -m PyInstaller --onedir --windowed --name MARK_XXXIX \
  --add-data "config:config" \
  --add-data "core:core" \
  --add-data "memory:memory" \
  --add-data "readme.md:." \
  main.py

echo ""
echo "✅ Packaging complete!"
echo "Run ./dist/MARK_XXXIX/MARK_XXXIX"
