#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -x "venv/bin/python" ]; then
  echo "Virtual environment not found. Run setup_unix.sh first."
  exit 1
fi

"$SCRIPT_DIR/venv/bin/python" "$SCRIPT_DIR/main.py"
