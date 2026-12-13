@echo off
setlocal enabledelayedexpansion
title Soundpad Studio — Windows One-Click Auto Installer
echo ======================================================
echo   Soundpad Studio — Windows One-Click Auto Installer
echo ======================================================
echo.

cd /d "%~dp0"

REM 1. Check Python 3
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [1/4] Python 3 not found. Installing via winget...
    where winget >nul 2>nul
    if %errorlevel% equ 0 (
        winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
        echo Please restart this script after Python finishes installing.
        pause
        exit /b 0
    ) else (
        echo ERROR: Please install Python 3.10+ from https://www.python.org/downloads/ (check "Add Python to PATH").
        pause
        exit /b 1
    )
) else (
    echo [1/4] Python found.
)

REM 2. Check FFmpeg
where ffmpeg >nul 2>nul
if %errorlevel% neq 0 (
    echo [2/4] FFmpeg not found. Installing via winget...
    where winget >nul 2>nul
    if %errorlevel% equ 0 (
        winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
    ) else (
        echo WARNING: FFmpeg not found. Install from https://ffmpeg.org/download.html for MP3/video support.
    )
) else (
    echo [2/4] FFmpeg found.
)

REM 3. Create .venv & install Python packages
echo [3/4] Setting up Python virtual environment (.venv)...
if not exist ".venv" (
    python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pywebview >nul 2>nul || echo Note: pywebview optional, using borderless Edge/Chrome app window.

REM 4. Launch Soundpad Studio
echo.
echo [4/4] Starting Soundpad Studio...
echo Tip: For Discord/OBS routing, install VB-Audio Virtual Cable (https://vb-audio.com/Cable/) and click "Auto-Setup" in the app!
echo.
python launcher.py
pause
