@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   byk1lla Soundpad Studio - Windows Launcher
echo ==================================================

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.10+ not found in PATH!
    echo Install from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)

where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo [WARN] ffmpeg not found! Attempting automatic install via winget...
    winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
    echo [INFO] If ffmpeg was just installed, close and re-run start_windows.bat.
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating Python virtual environment and installing dependencies...
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\pip.exe install -r requirements.txt
)

if not exist "config.json" (
    if exist "config.example.json" copy config.example.json config.json >nul
)

echo [2/3] Auto-detecting best Windows audio devices (WASAPI / VB-Cable)...
.venv\Scripts\python.exe -c "import sounddevice as sd; outs=[d['name'] for d in sd.query_devices() if d['max_output_channels']>0]; print('  Virtual Cable:', 'FOUND' if any('cable' in n.lower() or 'vb-audio' in n.lower() or 'voicemeeter' in n.lower() for n in outs) else 'NOT FOUND (install VB-Cable from https://vb-audio.com/Cable/ for Discord/Roblox)')"

echo [3/3] Launching byk1lla Soundpad Studio...
.venv\Scripts\python.exe launcher.py
