# Soundpad Studio — Public Roadmap

This roadmap tracks what has been built, what is actively being refined, and what is planned next. We avoid guessing release dates; items move forward as they are implemented and verified.

Want to help shape or build something below? Check [CONTRIBUTING.md](CONTRIBUTING.md) or open a [Feature Request](https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=feature_request.md).

---

## Completed

- [x] **Real-Time 44.1 kHz Dual-Bus Audio Mixer** (`engine_server.py`) with independent Headphone (`OUT`) and Virtual Cable (`SEND`) routing, live RMS meters, and optional master limiter.
- [x] **Automatic 48 kHz / 44.1 kHz Sample-Rate Fallback & Real-Time Resampling** for Windows WASAPI and Linux PipeWire/PulseAudio devices.
- [x] **Cross-Platform Auto-Setup (`POST /auto_setup`)** for macOS (BlackHole 2ch), Windows (VB-Cable + WDM-KS filtering), and Linux (PipeWire/PulseAudio `Soundpad_SEND` creation).
- [x] **Native macOS 14+ SwiftUI Studio App** (`SwiftApp/SoundpadStudio.swift`) with Apple Media Keys & Now Playing (`MediaPlayer`).
- [x] **Cross-Platform Windows & Linux Desktop Web UI** (`web/index.html`, `launcher.py`, `start_windows.bat`, `start_linux.sh`).
- [x] **Side-by-Side Dual DJ Decks (Deck A & Deck B)** with artwork, Crossfader, independent **Headphone (CUE)** vs **ON AIR (Mic)** routing, drag-and-drop track loading, `-10s/-5s/+5s/+10s` seeking, `mm:ss` timestamp jump, and `SET CUE` / `▶ CUE`.
- [x] **20 Live Mic FX Presets & 14 Live Music FX Presets** powered by Spotify Pedalboard & NumPy, plus Noise Gate and Self-Monitor.
- [x] **Soundpad Clip Board** with drag-and-drop audio/video import, inline clip renaming, one-click press-to-bind hotkeys, 3-second repeat-to-stop, and customizable global stop key.
- [x] **Bilingual Interface (`EN | TR`)** and in-app card-based Patch Notes viewer.
- [x] **Localhost Security Hardening (v1.5.0):** per-installation API token, `HttpOnly` Web UI session cookie, Host/Origin validation, magic-byte upload checks, atomic writes, and rollback-safe updater.
- [x] **Automated Unit & Concurrency Test Suite** (`tests/test_engine.py`).

---

## In Progress

- [ ] **Real-World Windows & Linux Hardware Verification:** Expanding community-verified testing matrices across Windows 10/11 (WASAPI/DirectSound + VB-Cable) and Linux distros (Ubuntu, Arch, Fedora with PipeWire/PulseAudio).
- [ ] **CI & Release Pipeline Expansion:** Automated cross-platform Python test matrix (`ubuntu-latest`, `macos-15`, `windows-latest`) and verified release packaging.
- [ ] **Updated Dual-Deck Screenshots & Demo Media:** Capturing fresh English & Turkish screenshots showcasing the side-by-side Deck A / Deck B layout.

---

## Next: v1.7.3

- [ ] **Document the local token limit:** State in `SECURITY.md` that any program on the same computer can get a session through `GET /`.
- [ ] **Temporary chat FX:** When an FX triggered from chat ends, it must not undo a mic preset the streamer picked in the meantime.
- [ ] **Code cleanup:** Remove unused code and merge the three copies of `_pitch_shift_realtime`.
- [ ] **Web UI hotkeys:** Browser shortcuts such as `Ctrl`/`Cmd` + key must not trigger soundpad clips.
- [ ] **Lighter `/state`:** Stop sending the whole changelog on every poll.

---

## Planned

- [ ] **Dedicated Packaging & Installers:** Streamlined one-command install scripts and packaged archives for Windows and Linux alongside the macOS `.app` bundle.
- [ ] **Soundpad Categories / Tabs:** Organize large soundboards into custom tabs/folders (e.g., Memes, Stream Alerts, SFX).
- [ ] **Per-Clip Volume & Fade Controls:** Set individual gain levels per soundpad clip without modifying source files.
- [ ] **Keyboard Shortcut Improvements on Windows/Linux:** Optional global hotkey support while the studio window is unfocused.
- [ ] **Expanded Localization:** Community-contributed translations beyond English and Turkish.

---

## Under Consideration

- [ ] **MIDI Controller Support:** Map hardware DJ controllers / launchpads to Deck A/B crossfader, CUE points, and soundpad triggers.
- [ ] **OBS WebSocket Integration:** Sync scene switches or on-screen "Now Playing" overlays directly with OBS Studio.
- [ ] **Audio Engine Modularization:** Split `engine_server.py` into cleanly separated `engine/` submodules (`dsp.py`, `mixer.py`, `api.py`, `updater.py`, `media.py`) while keeping single-command startup.
- [ ] **Custom User FX Preset Saving:** Save, export, and share custom Mic FX and Music FX slider presets as JSON.
