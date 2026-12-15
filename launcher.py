#!/usr/bin/env python3
"""Cross-platform native desktop window launcher for Soundpad Studio (Windows / Linux / macOS)."""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import webbrowser

import ensure_deps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_SCRIPT = os.path.join(BASE_DIR, "engine_server.py")
ENGINE_URL = "http://127.0.0.1:18492"
# engine_server.LOG_PATH ile aynı olmalı: arayüz ve hata raporu bu dosyayı okur
LOG_PATH = os.path.join(tempfile.gettempdir() if os.name == "nt" else "/tmp", "byk1lla_engine.log")


def engine_alive() -> bool:
    try:
        with urllib.request.urlopen(f"{ENGINE_URL}/state", timeout=0.6) as resp:
            return resp.status == 200
    except Exception:
        return False


def start_engine():
    if engine_alive():
        return
    try:
        log = open(LOG_PATH, "w", encoding="utf-8")
    except OSError:
        log = subprocess.DEVNULL
    # Windows'ta dosyaya yazarken varsayılan kodlama Türkçe harflerde hata verir
    kwargs = {"stdout": log, "stderr": log, "env": {**os.environ, "PYTHONIOENCODING": "utf-8"}}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([sys.executable, "-u", ENGINE_SCRIPT], cwd=BASE_DIR, **kwargs)
    for _ in range(40):
        if engine_alive():
            return
        time.sleep(0.25)


def open_app_window():
    """Open Soundpad Studio in a native OS window (pywebview) or isolated borderless desktop app window."""
    # 1. Best experience: native OS WebView window (WebView2 on Windows, WebKitGTK on Linux)
    try:
        import webview  # type: ignore
        webview.create_window(
            "Soundpad Studio",
            ENGINE_URL,
            width=1260,
            height=860,
            min_size=(960, 720),
            background_color="#0e111a",
        )
        webview.start()
        return
    except Exception:
        pass

    # 2. Fallback: isolated borderless desktop app window (zero address bar, own window/profile)
    profile_dir = os.path.join(os.path.expanduser("~"), ".soundpad_studio_app_profile")
    os.makedirs(profile_dir, exist_ok=True)
    candidates = []
    if os.name == "nt":
        for env_key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            root = os.environ.get(env_key, "")
            if root:
                candidates.extend([
                    os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe"),
                    os.path.join(root, "Google", "Chrome", "Application", "chrome.exe"),
                    os.path.join(root, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
                ])
    else:
        for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
            found = shutil.which(name)
            if found:
                candidates.append(found)

    for browser in candidates:
        if os.path.exists(browser):
            subprocess.Popen([
                browser,
                f"--app={ENGINE_URL}",
                f"--user-data-dir={profile_dir}",
                "--class=SoundpadStudio",
                "--window-size=1260,860",
                "--new-window",
            ])
            return

    webbrowser.open(ENGINE_URL)


if __name__ == "__main__":
    if not engine_alive():
        ensure_deps.ensure()  # kurulum sürerken start_engine'in 10 sn'lik beklemesi dolmasın
    start_engine()
    open_app_window()
    print(f"Soundpad Studio is running at {ENGINE_URL}")
