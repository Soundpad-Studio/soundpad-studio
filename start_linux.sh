#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "[1/2] Creating Python virtual environment and installing dependencies..."
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
fi

if [ ! -f "config.json" ] && [ -f "config.example.json" ]; then
  cp config.example.json config.json
fi

echo "[2/2] Launching byk1lla Soundpad Studio..."
.venv/bin/python3 launcher.py
