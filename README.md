# Soundpad Studio

<p align="center">
  <strong>English</strong> | <a href="README.tr.md">Türkçe Rehber</a> | <a href="docs/USER_GUIDE.md">Complete User Guide (EN)</a> | <a href="docs/USER_GUIDE.tr.md">Detaylı Rehber (TR)</a>
</p>

<p align="center">
  <strong>Soundpad Studio — Open-source audio control, dual-deck DJ mixer, live voice changer, and soundboard studio for desktop.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/macOS-14%2B%20Native%20SwiftUI-000000?style=flat-square&logo=apple" alt="macOS 14+ Native SwiftUI" />
  <img src="https://img.shields.io/badge/Windows%20%26%20Linux-Desktop%20Web%20UI-0078D6?style=flat-square&logo=linux&logoColor=white" alt="Windows & Linux Desktop UI" />
  <img src="https://img.shields.io/badge/Engine-Python%203.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+ Engine" />
  <img src="https://img.shields.io/badge/DSP-Pedalboard%20%2B%20NumPy-1DB954?style=flat-square" alt="Pedalboard + NumPy DSP" />
  <img src="https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square" alt="GPL-3.0 License" />
  <img src="https://img.shields.io/badge/Languages-EN%20%7C%20TR-orange?style=flat-square" alt="EN | TR" />
</p>

---

## Overview

**Soundpad Studio** is a free, open-source desktop audio studio built for gamers, streamers, voice-chat communities, and hobbyist DJs. It combines a low-latency **44.1 kHz dual-bus real-time audio mixer**, a **side-by-side Deck A / Deck B DJ mashup mixer** with headphone CUE vs. ON AIR routing, **20 live microphone voice FX**, **14 live music FX**, and a **customizable soundboard** — with zero ads, no app telemetry, and zero account lock-in.

---

## Screenshots

> *Note: The screenshots below were captured from the macOS SwiftUI studio interface. Updated screenshots showcasing the new side-by-side Deck A / Deck B layout are tracked on our [Roadmap](ROADMAP.md).*

### Main Studio Window
![Soundpad Studio Main Window](docs/screenshots/main-studio.png)

### Studio & Engine Settings Modal
![Soundpad Studio Settings](docs/screenshots/settings-modal.png)

---

## Main Features

- **Real-Time Dual-Bus Audio Mixer (`44.1 kHz` with automatic `48 kHz` resampling):**
  - Independently balance **Headphone Music**, **Discord / Broadcast Music**, **Microphone**, **Soundpad Clips**, and **Virtual Input (`BH_IN`)** with live RMS meters and an optional anti-clipping master limiter.
  - One-click **Auto-Setup (`POST /auto_setup`)** detects your headphones, microphone, and virtual audio cable across macOS, Windows, and Linux.
- **Side-by-Side Dual DJ Decks (Deck A & Deck B) & Mashup Mixer:**
  - Play two tracks simultaneously with full album artwork, transport controls, seek bar, `-10s / -5s / +5s / +10s` nudges, `mm:ss` timestamp jump, and **`SET CUE` / `▶ CUE`** drop markers.
  - **Independent Headphone (CUE) vs. ON AIR (Mic) Routing:** Preview Deck B privately in your headphones while Deck A plays live to Discord/OBS/games, then toggle Deck B **ON AIR** when ready.
  - **Drag & Drop** tracks directly onto Deck A or Deck B, blend with the **Crossfader**, and shape Deck B with `Full Mix`, `Vocal Focus`, or `Beat / Bass` modes + independent pitch and volume.
- **Built-in Music Search & Streaming (Spotify + YouTube + SoundCloud fallback):**
  - Search tracks, browse **Spotify Liked Songs** and full **Spotify Playlists** (with pagination for 100+ track playlists), manage a **Play Queue** via right-click / `⋯` menu, or follow external Spotify playback (`live_follow`).
  - Native **macOS Media Keys (F7/F8/F9)**, AirPods controls, and **Control Center Now Playing** integration (`MediaPlayer`).
- **20 Live Microphone FX (`LiveMicDSP` via Spotify Pedalboard):**
  - Presets: `Clean`, `Studio Reverb`, `Bath Echo`, `Police Radio`, `Megaphone`, `Toaster`, `Robot`, `Alien`, `Deep Voice`, `Demon`, `Chipmunk`, `Helium`, `Cave`, `Stadium`, `Darth Vader`, `Ghost`, `Telephone`, `Giant / Titan`, `Cyberpunk`, `Podcast Pro`.
  - Real-time sliders for Reverb, Pitch (`-12..+12 st`), Radio/Drive, Echo/Delay, Chorus, Robot (Ring Mod), Bitcrush, plus **Mic Noise Gate** and **Self-Monitor**.
- **14 Live Music FX (`LiveMusicDSP`):**
  - Presets: `Clean`, `Slowed + Reverb`, `Nightcore`, `Bass Boost`, `Underwater`, `8D Audio`, `Lo-Fi Radio`, `Concert Hall`, `Vaporwave`, `Outside Club`, `Psychedelic`, `Mega Bass`, `Vintage Phone`, `Cathedral`.
  - Real-time sliders for Pitch (`-12..+12 st`), Reverb, Bass Boost, Low-Pass Filter, and 8D Stereo Panning.
- **Customizable Soundboard:**
  - Drag-and-drop audio (`.mp3`, `.wav`, `.ogg`, `.flac`, `.m4a`) and video files (`.mp4`, `.mov`, `.mkv`, `.webm`, auto-extracted via `ffmpeg`).
  - Inline clip renaming, one-click press-to-bind hotkeys, per-clip Loop, Overlap toggle, 3-second repeat-to-stop, global pitch, and `Esc` + custom global stop hotkey.
- **Localhost Security Hardening (v1.5.0+):**
  - Bound strictly to `127.0.0.1:18492` with per-installation random API token (`~/.byk1lla_api_token`, `0600`), `HttpOnly; SameSite=Strict` Web UI session cookie, Host/Origin validation, magic-byte upload checks, and atomic config writes.
- **Bilingual UI (`EN | TR`) & In-App Patch Notes:** Instant language toggle and card-based release notes viewer.

---

## Supported Operating Systems

| Platform | Real-Time Audio Engine (`engine_server.py`) | Desktop Interface | Virtual Audio Cable | Verification Status | Setup Guide |
| :--- | :---: | :---: | :--- | :--- | :--- |
| **macOS 14+ (Apple Silicon & Intel)** | Supported | Native SwiftUI `.app` + Media Keys (+ Web UI) | BlackHole 2ch | Verified on macOS | [macOS Guide](docs/GUIDE_MACOS.md) |
| **Windows 10/11** | Supported | Borderless Desktop Web UI (`start_windows.bat`) | VB-Audio Virtual Cable (WASAPI / DirectSound) | Code & CI tested; community hardware feedback welcome | [Windows Guide](docs/GUIDE_WINDOWS.md) |
| **Linux** | Supported | Borderless Desktop Web UI (`start_linux.sh`) | PipeWire / PulseAudio (`Soundpad_SEND` auto-created) | Code & CI tested; community hardware feedback welcome | [Linux Guide](docs/GUIDE_LINUX.md) |

---

## Requirements

- **Python 3.10+**
- **FFmpeg** installed and available on `PATH`
- **Virtual Audio Driver** (required for routing audio into Discord, OBS, or games):
  - **macOS:** [BlackHole 2ch](https://existential.audio/blackhole/) (`brew install blackhole-2ch`)
  - **Windows:** [VB-Audio Virtual Cable](https://vb-audio.com/Cable/) (installed separately by the user)
  - **Linux:** PipeWire or PulseAudio with `pactl`
- **macOS Native App Build (optional):** macOS 14+ with Xcode Command Line Tools (`swiftc`)

---

## Installation & Quick Start (One-Click Auto-Installers)

### macOS (Native SwiftUI App — Automatic Setup)

```bash
git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x install_macos.sh
./install_macos.sh
```

> `install_macos.sh` automatically checks/installs Homebrew, Python 3, FFmpeg, BlackHole 2ch, creates `.venv`, compiles `~/Applications/byk1lla Soundpad Studio.app`, and launches it. Prebuilt macOS archives are also available on [GitHub Releases](https://github.com/Soundpad-Studio/soundpad-studio/releases). macOS blocks a downloaded app on first launch: open **System Settings > Privacy & Security** and click **Open Anyway** ([details](docs/GUIDE_MACOS.md#downloaded-the-zip-instead)).

### Windows (10/11 — Automatic Setup)

1. Clone or download this repository and double-click **`install_windows.bat`**.
2. It automatically installs Python 3.12 & FFmpeg via `winget` (if missing), sets up `.venv`, installs dependencies, and launches Soundpad Studio.
3. For Discord/OBS routing, install [VB-Audio Virtual Cable](https://vb-audio.com/Cable/) and click **Auto-Setup** inside the app (see [docs/GUIDE_WINDOWS.md](docs/GUIDE_WINDOWS.md)).

### Linux (PipeWire / PulseAudio — Automatic Setup)

```bash
git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x install_linux.sh
./install_linux.sh
```

> `install_linux.sh` auto-detects `apt`, `pacman`, or `dnf`, installs Python/FFmpeg/PortAudio/libsndfile, sets up `.venv`, creates a desktop launcher, and starts Soundpad Studio (see [docs/GUIDE_LINUX.md](docs/GUIDE_LINUX.md)).

---

## Build & Development Instructions

```bash
# Create virtual environment and install Python dependencies
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run automated unit, security, and concurrency tests
python3 -m unittest discover -s tests -v

# Validate Python syntax
python3 -m py_compile engine_server.py launcher.py

# Start the local engine directly
python3 engine_server.py
```

---

## Configuration

- **Local Configuration (`config.json`):** Automatically created in the repository root with `0600` permissions (gitignored). See [config.example.json](config.example.json) for all available fields.
- **Optional Spotify API Credentials:** To load your Spotify Liked Songs and Playlists, enter your Spotify Developer `Client ID` and `Client Secret` inside **Settings → Spotify API**. Credentials are stored only in your local `config.json` and are never exposed by `/state` or committed to Git.
- **Localhost API Token:** On first launch, `engine_server.py` generates a random 256-bit token at `~/.byk1lla_api_token` (`0600`). Native clients authenticate `POST` requests with `X-Studio-Token`; the built-in Web UI uses an automatic `HttpOnly; SameSite=Strict` session cookie issued on `GET /`.

---

## Architecture

```mermaid
flowchart LR
    UI["Native macOS SwiftUI App<br/>or Cross-Platform Web UI"] <-->|Authenticated Local REST API<br/>127.0.0.1:18492| API["engine_server.py<br/>ThreadingHTTPServer"]
    API --> MIX["mixer_worker (44.1 kHz)<br/>sounddevice + NumPy"]
    MIC["Hardware Mic"] --> MFX["LiveMicDSP<br/>(Pedalboard + Pitch + Gate)"] --> MIX
    DA["Deck A Stream<br/>(yt-dlp / FFmpeg)"] --> DAFX["LiveMusicDSP<br/>(14 Presets + 5 Sliders)"] --> MIX
    DB["Deck B Stream<br/>(yt-dlp / FFmpeg)"] --> DBFX["LiveDeckBDSP<br/>(Full / Vocal / Beat + Pitch)"] --> MIX
    PAD["Soundpad Clips<br/>(soundfile / FFmpeg)"] --> MIX
    MIX --> EAR["Headphones (OUT / CUE)"]
    MIX --> SEND["Virtual Cable (SEND / ON AIR)<br/>→ Discord / OBS / Games"]
```

---

## Troubleshooting

- **No sound in Discord, OBS, or games:** Click **Auto-Setup**, verify **SEND / ON AIR** is enabled on the active deck or mic, and select your virtual cable as the input device in Discord/OBS.
- **48 kHz vs. 44.1 kHz device errors:** Soundpad Studio automatically negotiates sample rates and resamples in real time. If you switch headphones or USB mics, click **Settings → Reset Audio Streams**.
- **Diagnostic logs:** Open **Settings → Live Engine Logs** to inspect audio device selection, stream status, and `yt-dlp`/`ffmpeg` output.
- For OS-specific fixes, consult [SUPPORT.md](SUPPORT.md) and the platform guides in `docs/`.

---

## Roadmap & Changelog

- **Public Roadmap:** [ROADMAP.md](ROADMAP.md)
- **Bilingual Changelog (EN / TR):** [CHANGELOG.md](CHANGELOG.md)

---

## Contributing & Community

Contributions of all kinds — bug fixes, cross-platform hardware testing, new DSP presets, translations, and documentation — are welcome!

- **Contribution Guide:** [CONTRIBUTING.md](CONTRIBUTING.md)
- **Code of Conduct:** [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- **Security Policy:** [SECURITY.md](SECURITY.md)
- **Support:** [SUPPORT.md](SUPPORT.md)
- **Report a Bug:** [Open a Bug Report](https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=bug_report.md)
- **Suggest a Feature:** [Open a Feature Request](https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=feature_request.md)

---

## Acknowledgements

Soundpad Studio is built on top of outstanding open-source audio software, including **Spotify Pedalboard**, **NumPy**, **python-sounddevice** (PortAudio), **PySoundFile** (libsndfile), **Spotipy**, **yt-dlp**, **FFmpeg**, **BlackHole**, and **PipeWire/PulseAudio**. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for full license attribution.

---

## License

Released under the [GNU General Public License v3.0 (GPL-3.0)](LICENSE). Any derivative works or distributions must also be licensed under GPL-3.0.
