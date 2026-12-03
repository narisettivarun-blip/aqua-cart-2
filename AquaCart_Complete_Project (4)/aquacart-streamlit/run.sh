#!/usr/bin/env bash
# Run Aqua Cart on macOS / Linux:  ./run.sh   (or double-click "Run in Terminal")
cd "$(dirname "$0")" || exit 1
command -v python3 >/dev/null 2>&1 || { echo "Please install Python 3.12 first."; exit 1; }
exec python3 run.py
