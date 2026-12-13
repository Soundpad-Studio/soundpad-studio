# byk1lla Soundpad Studio

<p align="center">
  <strong>English</strong> | <a href="README.tr.md">Türkçe Rehber (README.tr.md)</a>
</p>

<p align="center">
  <strong>Real-time Soundpad, Live Mic Voice Changer (14 Presets), Live Music FX (Pitch / Slowed+Reverb / 8D / Bass Boost), and Spotify/YouTube Discord Audio Mixer</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/macOS-14%2B%20SwiftUI-000000?style=flat-square&logo=apple" alt="macOS 14+ SwiftUI" />
  <img src="https://img.shields.io/badge/Engine-Python%203.10%2B%20Cross--Platform-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python Engine" />
  <img src="https://img.shields.io/badge/DSP-Spotify%20Pedalboard%20%2B%20NumPy-1DB954?style=flat-square" alt="Pedalboard DSP" />
  <img src="https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square" alt="GPL-3.0 License" />
  <img src="https://img.shields.io/badge/Languages-EN%20%7C%20TR-orange?style=flat-square" alt="EN | TR" />
</p>

---

## Screenshots

### Main Studio (Music Player, Live Music FX, 5-Channel Mixer, Live Mic FX)
![byk1lla Soundpad Studio Main Window](docs/screenshots/main-studio.png)

### Studio & Engine Settings Modal
![byk1lla Soundpad Studio Settings](docs/screenshots/settings-modal.png)

---

## Features

- **Dual-Bus Real-Time Audio Mixer (`44.1 kHz`):** Independently control **Headphone Music**, **Discord Music**, **Microphone**, **Soundpad Clips**, and **Virtual Input (`BH_IN`)** with live RMS level meters and optional anti-clipping master limiter.
- **Built-in Music Client (Spotify + YouTube + SoundCloud fallback):**
  - Search songs, load **Spotify Liked Songs**, browse & open **Spotify Playlists** (full pagination for 100+ track playlists), or follow your external Spotify desktop app (`live_follow`).
  - Automatic YouTube (`yt-dlp`) streaming with seamless SoundCloud (`scsearch1:`) fallback.
  - Native **macOS Media Keys (F7/F8/F9)**, AirPods controls, and **Control Center Now Playing** integration (`MediaPlayer`).
- **Live Music FX (`LiveMusicDSP`):**
  - **8 Presets:** `Clean`, `Slowed + Reverb`, `Nightcore`, `Bass Boost`, `Underwater`, `8D Audio`, `Lo-Fi Radio`, `Concert Hall`
  - **5 Real-Time Sliders:** Pitch (`-12` to `+12 st`), Reverb, Bass Boost (125 Hz Low-Shelf), Underwater Low-Pass Filter, 8D Stereo Panning.
- **Live Mic FX (`LiveMicDSP` powered by Spotify Pedalboard):**
  - **14 Presets:** `Clean`, `Studio Reverb`, `Bath Echo (Hamam)`, `Police Radio`, `Megaphone`, `Toaster`, `Robot`, `Alien`, `Deep Voice`, `Demon`, `Chipmunk`, `Helium`, `Cave`, `Stadium`
  - **7 Real-Time Sliders:** Reverb, Pitch (`-12` to `+12 st`), Radio/Drive, Echo/Delay, Chorus, Robot (Ring Mod), Bitcrush — plus **Mic Noise Gate** and **Self-Monitor**.
- **Soundpad Board:**
  - Drag/import `.mp3`, `.wav`, `.ogg`, `.flac`, `.m4a` and video files (`.mp4`, `.mov`, `.mkv`, `.webm` auto-converted via `ffmpeg`).
  - Per-clip **Loop**, **Overlap**, **Global Pitch (`0.7x–1.4x`)**, **Custom Hotkeys**, and instant **`Esc` Mute All**.
- **Bilingual UI (`EN | TR`):** Instant language switching from the top bar.

---

## Platform Support & Detailed Guides

| Platform | Real-Time Audio Engine (`engine_server.py`) | Desktop GUI | Virtual Audio Cable | Setup Guide |
| :--- | :---: | :---: | :--- | :--- |
| **macOS 14+** | Full Support | Native SwiftUI `.app` + Media Keys (+ Web UI) | BlackHole 2ch | [macOS Guide](docs/GUIDE_MACOS.md) |
| **Windows 10/11** | Full Support | Full Studio UI (`start_windows.bat` / `launcher.py`) | VB-Audio Virtual Cable | [Windows Guide](docs/GUIDE_WINDOWS.md) |
| **Linux** | Full Support | Full Studio UI (`start_linux.sh` / `launcher.py`) | PipeWire / PulseAudio Null Sink | [Linux Guide](docs/GUIDE_LINUX.md) |

---

## Quick Start (macOS)

```bash
# 1. Install prerequisites
brew install python ffmpeg blackhole-2ch

# 2. Clone & build the .app bundle
git clone https://github.com/byk1lla/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x build.sh
./build.sh

# 3. Launch
open ~/Applications/"byk1lla Soundpad Studio.app"
```

> Or download the prebuilt macOS bundle from [**GitHub Releases**](https://github.com/byk1lla/soundpad-studio/releases).

---

## Architecture

```mermaid
flowchart LR
    UI["SwiftUI App / HTTP Client<br/>(macOS MediaPlayer + EN/TR UI)"] <-->|REST JSON<br/>127.0.0.1:18492| API["engine_server.py<br/>ThreadingHTTPServer"]
    API --> MIX["mixer_worker (44.1 kHz)<br/>sounddevice + NumPy"]
    MIC["Hardware Mic"] --> MFX["LiveMicDSP<br/>(Pedalboard + Pitch + Gate)"] --> MIX
    MUS["yt-dlp / FFmpeg Stream<br/>(Spotify / YT / SoundCloud)"] --> MUSFX["LiveMusicDSP<br/>(Pitch + Reverb + Bass + 8D)"] --> MIX
    PAD["Soundpad Clips<br/>(soundfile / FFmpeg)"] --> MIX
    MIX --> EAR["Headphones (OUT)"]
    MIX --> SEND["Virtual Cable (SEND)<br/>→ Discord / OBS"]
```

---

## Local Engine REST API (`http://127.0.0.1:18492`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/state` | Full engine state, devices, sounds, tracks, levels, FX, and logs |
| `POST` | `/settings` | Update mixer gains, FX sliders, `noise_gate`, `limiter_enabled`, toggles |
| `POST` | `/mic_preset` | Apply Mic FX preset (`{"preset": "demon"}`) |
| `POST` | `/music_preset` | Apply Music FX preset (`{"preset": "slowed_reverb"}`) |
| `POST` | `/devices` | Update `out_device`, `send_device`, `mic_device`, `bh_device`, `send_enabled` |
| `POST` | `/search` | Search tracks (`{"query": "Daft Punk"}`) |
| `POST` | `/play_track` | Stream a track to headphones & Discord |
| `POST` | `/toggle_pause` | Toggle pause or set explicit `{"paused": true/false}` |
| `POST` | `/next_track` | Skip forward/back (`{"step": 1}` or `{"step": -1}`) |
| `POST` | `/seek_music` | Seek current track (`{"seconds": 45.0}`) |
| `POST` | `/play` | Trigger a soundpad clip (`{"filename": "clip.mp3"}`) |
| `POST` | `/stop_all` | Stop all soundpad clips and music |
| `POST` | `/clear_cache` | Clear decoded audio & duration caches |
| `POST` | `/rescan_devices` | Reset & reopen audio streams |
| `POST` | `/restart_engine` | Cleanly restart the audio engine process |

---

## Patch Notes & Feedback

- **Patch Notes (EN / TR):** See [CHANGELOG.md](CHANGELOG.md)
- **Report a Bug:** [Open a Bug Report](https://github.com/byk1lla/soundpad-studio/issues/new?template=bug_report.md)
- **Give Feedback / Feature Request:** [Suggest a Feature](https://github.com/byk1lla/soundpad-studio/issues/new?template=feature_request.md)

---

## License

Released under the [GNU General Public License v3.0 (GPL-3.0)](LICENSE). Any derivative works or distributions must also be licensed under GPL-3.0.
