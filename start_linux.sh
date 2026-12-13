#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=================================================="
echo "  byk1lla Soundpad Studio - Linux Launcher"
echo "=================================================="

if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] python3 not found! Install Python 3.10+ first."
  exit 1
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "[WARN] ffmpeg not found! Music streaming & MP4 import require ffmpeg."
  echo "       Ubuntu/Debian: sudo apt install ffmpeg libportaudio2 libsndfile1 pulseaudio-utils"
  echo "       Arch:          sudo pacman -S ffmpeg portaudio libsndfile libpulse"
  echo "       Fedora:        sudo dnf install ffmpeg portaudio libsndfile pulseaudio-utils"
fi

# Auto-create virtual microphone sink on PipeWire / PulseAudio
if command -v pactl >/dev/null 2>&1; then
  if ! pactl list short sinks | grep -q "soundpad_send"; then
    echo "[1/3] Creating PipeWire/PulseAudio virtual microphone (Soundpad_SEND)..."
    pactl load-module module-null-sink \
      sink_name=soundpad_send \
      sink_properties=device.description=Soundpad_SEND \
      rate=44100 channels=2 >/dev/null || true
  fi
fi

if [ ! -d ".venv" ]; then
  echo "[2/3] Creating Python virtual environment and installing dependencies..."
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
fi

if [ ! -f "config.json" ] && [ -f "config.example.json" ]; then
  cp config.example.json config.json
fi

echo "[3/3] Launching byk1lla Soundpad Studio..."
.venv/bin/python3 launcher.py
