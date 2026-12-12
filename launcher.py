#!/usr/bin/env python3
"""Cross-platform launcher for byk1lla Soundpad Studio (Windows / Linux / macOS)."""

import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_SCRIPT = os.path.join(BASE_DIR, "engine_server.py")
ENGINE_URL = "http://127.0.0.1:18492"


def engine_alive() -> bool:
    try:
        with urllib.request.urlopen(f"{ENGINE_URL}/state", timeout=0.6) as resp:
            return resp.status == 200
    except Exception:
        return False


def start_engine():
    if engine_alive():
        return
    kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([sys.executable, "-u", ENGINE_SCRIPT], cwd=BASE_DIR, **kwargs)
    for _ in range(30):
        if engine_alive():
            return
        time.sleep(0.25)


def open_app_window():
    """Open the Studio UI in borderless app mode (Chrome/Edge/Chromium) or default browser."""
    candidates = []
    if os.name == "nt":
        for env_key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            root = os.environ.get(env_key, "")
            if root:
                candidates.extend([
                    os.path.join(root, "Google", "Chrome", "Application", "chrome.exe"),
                    os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe"),
                    os.path.join(root, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
                ])
    else:
        for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
            found = shutil.which(name)
            if found:
                candidates.append(found)

    for browser in candidates:
        if os.path.exists(browser):
            subprocess.Popen([browser, f"--app={ENGINE_URL}", "--window-size=1180,860"])
            return

    webbrowser.open(ENGINE_URL)


if __name__ == "__main__":
    start_engine()
    open_app_window()
    print(f"byk1lla Soundpad Studio is running at {ENGINE_URL}")
