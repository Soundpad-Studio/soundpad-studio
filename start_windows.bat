@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Creating Python virtual environment and installing dependencies...
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\pip.exe install -r requirements.txt
)

if not exist "config.json" (
    if exist "config.example.json" copy config.example.json config.json >nul
)

echo [2/2] Launching byk1lla Soundpad Studio...
.venv\Scripts\python.exe launcher.py
