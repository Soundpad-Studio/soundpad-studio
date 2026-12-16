# Contributing to Soundpad Studio

Thank you for your interest in contributing to **Soundpad Studio**! Every bug report, documentation improvement, translation fix, and pull request helps make open-source desktop audio routing better for everyone.

---

## Code of Conduct

All contributors and community members are expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

---

## Ways to Contribute

- **Report Bugs:** Open a [Bug Report](https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=bug_report.md) with your OS, app version, virtual audio cable, and engine logs.
- **Suggest Features & Presets:** Open a [Feature Request](https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=feature_request.md).
- **Improve Documentation:** Help refine platform guides (`docs/GUIDE_MACOS.md`, `docs/GUIDE_WINDOWS.md`, `docs/GUIDE_LINUX.md`), troubleshooting steps, or translations.
- **Fix Bugs or Build Features:** Look for issues labeled `good first issue` or `help wanted`.
- **Test Across Platforms:** Real-world testing on Windows (WASAPI / DirectSound / VB-Cable), Linux (PipeWire / PulseAudio), and macOS (Apple Silicon & Intel / BlackHole) is especially valuable.

---

## Local Development Setup

### Prerequisites
- **Python 3.10+**
- **FFmpeg** on `PATH`
- **macOS (optional native app):** Xcode Command Line Tools (`swiftc`) and macOS 14+
- **Virtual Audio Cable (for full audio routing tests):** BlackHole 2ch (macOS), VB-Audio Virtual Cable (Windows), or PipeWire/PulseAudio (`pactl` on Linux)

### 1. Fork & Clone

```bash
git clone https://github.com/<your-username>/soundpad-studio.git
cd soundpad-studio
```

### 2. Create a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run the Test Suite

```bash
python3 -m unittest discover -s tests -v
```

### 4. Syntax & Build Verification

```bash
# Verify Python engine & launcher
python3 -m py_compile engine_server.py launcher.py

# macOS only: verify SwiftUI app compilation
swiftc -O -framework MediaPlayer SwiftApp/SoundpadStudio.swift -o /tmp/SoundpadStudioCheck
```

---

## Architecture Overview

| File | Role |
| :--- | :--- |
| `engine_server.py` | Cross-platform Python HTTP API (`127.0.0.1:18492`) + real-time 44.1 kHz dual-bus audio mixer, DSP (`LiveMicDSP`, `LiveMusicDSP`, `LiveDeckBDSP`), Deck A/B playback, and updater |
| `SwiftApp/SoundpadStudio.swift` | Native macOS 14+ SwiftUI desktop app with Apple Media Keys (`MediaPlayer`) and bilingual EN/TR UI |
| `web/index.html` | Cross-platform desktop web UI served locally for Windows, Linux, and macOS |
| `launcher.py` | Cross-platform launcher that starts `engine_server.py` and opens `web/index.html` in a borderless app window |
| `tests/test_engine.py` | Automated unit, security, file-handling, and concurrency tests |

---

## Engineering & Security Guidelines

- **Real-Time Audio Safety:** Never perform blocking network requests, disk I/O, or heavy allocations inside `sounddevice` audio callbacks. Protect shared engine state with appropriate locks.
- **Localhost API Security:** All `POST` endpoints require `X-Studio-Token` or the `HttpOnly` `sp_session` cookie and must validate `Host`/`Origin`, `Content-Type`, body size, and input ranges. Never expose `~/.byk1lla_api_token` or `config.json` secrets in logs or API responses.
- **Standalone `swiftc` Compatibility (macOS):** `SwiftApp/SoundpadStudio.swift` is compiled directly with `swiftc` without an Xcode project. Store UI state as `@Published` properties on `StudioStore` rather than relying on SwiftUI macro plugins unavailable in Command Line Tools.
- **Cross-Platform Mindset:** Avoid OS-specific assumptions in `engine_server.py` and `launcher.py`. Guard macOS/Windows/Linux logic with `sys.platform` and provide graceful fallbacks.
- **No Secrets or Copyrighted Media:** Never commit `config.json`, `.env`, API tokens, or copyrighted sound clips in `sounds/`.

---

## Pull Request Process

1. Create a descriptive feature or fix branch from `main`:
   ```bash
   git checkout -b fix/short-description
   ```
2. Keep pull requests focused on a single bug, feature, or documentation improvement.
3. Add or update unit tests in `tests/test_engine.py` when changing engine behavior or security rules.
4. Run `python3 -m unittest discover -s tests -v` and `python3 -m py_compile engine_server.py launcher.py`.
5. Update `CHANGELOG.md` (under the relevant section) and documentation if user-facing behavior changes.
6. Open a Pull Request using the repository PR template and clearly state what was verified (including whether real audio hardware was tested).

---

## Licensing

Soundpad Studio is licensed under the **GNU General Public License v3.0 (GPL-3.0)**. By submitting a contribution, you agree that your contribution will be licensed under the GPL-3.0 license as documented in [LICENSE](LICENSE).
