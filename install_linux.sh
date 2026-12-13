#!/usr/bin/env bash
set -euo pipefail

echo "===================================================="
echo "  Soundpad Studio — Linux One-Click Auto Installer"
echo "===================================================="

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 1. Install system dependencies based on package manager
echo "[1/4] Checking system audio & media dependencies..."
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y python3 python3-venv python3-pip ffmpeg libportaudio2 libsndfile1 pulseaudio-utils
elif command -v pacman >/dev/null 2>&1; then
  sudo pacman -Sy --noconfirm python ffmpeg portaudio libsndfile libpulse
elif command -v dnf >/dev/null 2>&1; then
  sudo dnf install -y python3 python3-pip ffmpeg portaudio libsndfile pulseaudio-utils
else
  echo "Unknown package manager. Please ensure python3, venv, ffmpeg, portaudio, libsndfile, and pactl are installed."
fi

# 2. Setup Python venv & install dependencies
echo "[2/4] Setting up Python virtual environment (.venv)..."
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
python3 -m pip install --upgrade pip >/dev/null
pip install -r requirements.txt

# 3. Create desktop shortcut (~/.local/share/applications/soundpad-studio.desktop)
echo "[3/4] Creating Linux desktop launcher..."
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/soundpad-studio.desktop" << EOF
[Desktop Entry]
Name=Soundpad Studio
Comment=Open-source desktop audio control, DJ mixer, voice FX & soundboard
Exec=/bin/bash -lc "cd '$SCRIPT_DIR' && ./start_linux.sh"
Terminal=false
Type=Application
Categories=AudioVideo;Audio;
EOF
chmod +x start_linux.sh

# 4. Launch Soundpad Studio
echo "[4/4] Launching Soundpad Studio..."
./start_linux.sh
