#!/usr/bin/env bash
set -euo pipefail

echo "=================================================="
echo "  Soundpad Studio — macOS One-Click Auto Installer"
echo "=================================================="

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 1. Check / Install Homebrew
if ! command -v brew >/dev/null 2>&1; then
  echo "[1/5] Homebrew not found. Installing Homebrew..."
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  if [ -x /opt/homebrew/bin/brew ]; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
  elif [ -x /usr/local/bin/brew ]; then
    eval "$(/usr/local/bin/brew shellenv)"
  fi
else
  echo "[1/5] Homebrew found."
fi

# 2. Install Python 3, FFmpeg, BlackHole 2ch
echo "[2/5] Checking Python 3, FFmpeg, and BlackHole 2ch..."
command -v python3 >/dev/null 2>&1 || brew install python
command -v ffmpeg >/dev/null 2>&1 || brew install ffmpeg
if ! system_profiler SPAudioDataType 2>/dev/null | grep -qi "BlackHole"; then
  echo "Installing BlackHole 2ch virtual audio driver (required for Discord/OBS routing)..."
  brew install blackhole-2ch || echo "Note: BlackHole install skipped or requires password. You can install it later via 'brew install blackhole-2ch'."
fi

# 3. Create Python virtual environment & install dependencies
echo "[3/5] Setting up Python virtual environment (.venv)..."
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
python3 -m pip install --upgrade pip >/dev/null
pip install -r requirements.txt

# 4. Build native macOS SwiftUI .app bundle
echo "[4/5] Building native macOS app (~/Applications/byk1lla Soundpad Studio.app)..."
if [ -f "build.sh" ]; then
  chmod +x build.sh
  ./build.sh
else
  mkdir -p "$HOME/Applications/byk1lla Soundpad Studio.app/Contents/MacOS"
  swiftc -framework MediaPlayer SwiftApp/SoundpadStudio.swift -o "$HOME/Applications/byk1lla Soundpad Studio.app/Contents/MacOS/SoundpadStudio"
fi

# 5. Launch Soundpad Studio
echo "[5/5] Launching Soundpad Studio..."
open "$HOME/Applications/byk1lla Soundpad Studio.app"
echo "Done! Soundpad Studio is installed and running."
