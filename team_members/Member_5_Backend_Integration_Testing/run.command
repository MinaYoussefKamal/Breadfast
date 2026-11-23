#!/usr/bin/env bash
# One-click launcher for macOS / Linux.
#   Double-click this file in Finder, or run:  ./run.command
# It creates a virtual environment, installs dependencies, and starts BreadFast.
set -e
cd "$(dirname "$0")"

PY=$(command -v python3 || command -v python || true)
if [ -z "$PY" ]; then
  echo "Python 3.10+ is required. Install it from https://www.python.org/downloads/ and try again."
  read -r -p "Press Enter to close..." _ ; exit 1
fi
if ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
  echo "Python 3.10 or newer is required (found: $("$PY" --version))."
  read -r -p "Press Enter to close..." _ ; exit 1
fi

if [ ! -d .venv ]; then
  echo "Setting up (first run only)..."
  "$PY" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

# Reinstall only when requirements.txt changes.
STAMP=".venv/.requirements.stamp"
if [ ! -f "$STAMP" ] || ! cmp -s requirements.txt "$STAMP"; then
  python -m pip install --quiet --upgrade pip
  python -m pip install --quiet -r requirements.txt
  cp requirements.txt "$STAMP"
fi

BREADFAST_OPEN_BROWSER=1 exec python app.py
