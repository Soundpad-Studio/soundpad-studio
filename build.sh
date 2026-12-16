#!/usr/bin/env bash
set -euo pipefail

APP_NAME="byk1lla Soundpad Studio"
APP_BUNDLE="${HOME}/Applications/${APP_NAME}.app"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}"

echo "==> [1/4] Setting up Python virtual environment..."
if [ ! -d "${SCRIPT_DIR}/.venv" ]; then
  python3 -m venv "${SCRIPT_DIR}/.venv"
fi
"${SCRIPT_DIR}/.venv/bin/pip" install --upgrade pip >/dev/null
"${SCRIPT_DIR}/.venv/bin/pip" install -r "${SCRIPT_DIR}/requirements.txt"

echo "==> [2/4] Verifying engine_server.py syntax..."
"${SCRIPT_DIR}/.venv/bin/python3" -m py_compile "${SCRIPT_DIR}/engine_server.py"

echo "==> [3/4] Creating macOS .app bundle at ${APP_BUNDLE}..."
mkdir -p "${APP_BUNDLE}/Contents/MacOS" "${APP_BUNDLE}/Contents/Resources"

APP_VERSION="$(python3 -c 'import re; m=re.search(r"APP_VERSION\s*=\s*\"([^\"]+)\"", open("engine_server.py").read()); print(m.group(1) if m else "1.5.0")')"

cat > "${APP_BUNDLE}/Contents/Info.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>SoundpadStudio</string>
    <key>CFBundleIconFile</key>
    <string>AppIcon</string>
    <key>CFBundleIdentifier</key>
    <string>com.byk1lla.soundpadstudio</string>
    <key>CFBundleName</key>
    <string>byk1lla Soundpad Studio</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>${APP_VERSION}</string>
    <key>CFBundleVersion</key>
    <string>1</string>
    <key>LSMinimumSystemVersion</key>
    <string>14.0</string>
    <key>NSMicrophoneUsageDescription</key>
    <string>Soundpad Studio needs microphone access for live Mic FX and Discord routing.</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
EOF

# Uygulama ~/Applications'a, motor bu klasöre kuruluyor: uygulama motoru nerede arayacağını bilsin
plutil -replace SoundpadEngineDir -string "${SCRIPT_DIR}" "${APP_BUNDLE}/Contents/Info.plist"

"${SCRIPT_DIR}/.venv/bin/python3" "${SCRIPT_DIR}/make_icon.py" "${APP_BUNDLE}"

echo "==> [4/4] Compiling SwiftUI app with swiftc..."
swiftc -O -framework MediaPlayer \
  "${SCRIPT_DIR}/SwiftApp/SoundpadStudio.swift" \
  -o "${APP_BUNDLE}/Contents/MacOS/SoundpadStudio.new"
mv -f "${APP_BUNDLE}/Contents/MacOS/SoundpadStudio.new" "${APP_BUNDLE}/Contents/MacOS/SoundpadStudio"  # açık uygulamanın dosyası ezilmesin
rm -f "${APP_BUNDLE}/Contents/MacOS/SoundpadStudio.bak"  # eski güncelleyicinin yedeği imzayı geçersiz kılar
codesign --force --sign - "${APP_BUNDLE}"
codesign --verify --strict "${APP_BUNDLE}"

if [ ! -f "${SCRIPT_DIR}/config.json" ] && [ -f "${SCRIPT_DIR}/config.example.json" ]; then
  cp "${SCRIPT_DIR}/config.example.json" "${SCRIPT_DIR}/config.json"
  echo "==> Created config.json from config.example.json (add your Spotify credentials there if desired)."
fi

echo "==> Build complete! Launch with: open \"${APP_BUNDLE}\""
