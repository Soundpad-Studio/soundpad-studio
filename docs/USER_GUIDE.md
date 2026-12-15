# Soundpad Studio — Complete User Guide

> **Language:** **English** | [Türkçe Rehber (USER_GUIDE.tr.md)](USER_GUIDE.tr.md)

Welcome to the complete visual guide for **Soundpad Studio v1.6.0**. This guide walks you through one-click installation, virtual audio routing, **Normal Mode vs. DJ Mix Mode**, **Auto-DJ BPM Beatmatching**, **Live Mix Recording (WAV/MP3)**, **20 Mic FX**, **14 Music FX**, and **Soundpad shortcuts**.

---

## 1. One-Click Installation ("Plug & Play")

### macOS 14+ (Native SwiftUI App)
```bash
git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x install_macos.sh
./install_macos.sh
```
`install_macos.sh` installs Homebrew (if missing), Python 3, FFmpeg, BlackHole 2ch, creates `.venv`, compiles `~/Applications/byk1lla Soundpad Studio.app`, and launches it automatically.

### Windows 10/11
1. Download or clone the repository and double-click **`install_windows.bat`**.
2. Install [VB-Audio Virtual Cable](https://vb-audio.com/Cable/) for Discord/OBS/game routing.
3. Click **Auto-Setup** inside Soundpad Studio.

### Linux (PipeWire / PulseAudio)
```bash
git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x install_linux.sh
./install_linux.sh
```

---

## 2. Interface Overview

![Soundpad Studio Main Window](screenshots/main-studio.png)

### Audio Signal Flow
```mermaid
flowchart LR
    A["Deck A (Music + 14 FX)"] --> CF["Crossfader / Auto-DJ BPM Sync"]
    B["Deck B (Mashup + Vocal/Beat EQ)"] --> CF
    MIC["Hardware Mic + 20 Pedalboard FX"] --> MIX["44.1 kHz Dual-Bus Mixer"]
    PAD["Soundpad Clips + Hotkeys"] --> MIX
    CF --> MIX
    MIX -->|"Headphones (OUT / CUE)"| EAR["Your Ears (Private CUE)"]
    MIX -->|"Virtual Cable (SEND / ON AIR)"| DC["Discord / OBS / Roblox / Games"]
    MIX -->|"Non-Blocking Background Thread"| REC["Mix Recorder (MP3 320k / WAV)"]
```

---

## 3. Audio Routing Setup (Discord, OBS, Games)

1. Click **Auto-Setup** in the top bar (or Audio Routing section).
2. In **Discord / OBS / Game Settings**, set your **Input Device (Microphone)** to:
   - **macOS:** `BlackHole 2ch`
   - **Windows:** `CABLE Output (VB-Audio Virtual Cable)`
   - **Linux:** `Monitor of Soundpad_SEND`
3. Keep **Send to Discord (SEND)** enabled. If you plug in new headphones or a USB mic, open **Settings → Reset Audio Streams**.

For OS-specific troubleshooting, see:
- [macOS Guide](GUIDE_MACOS.md)
- [Windows Guide](GUIDE_WINDOWS.md)
- [Linux Guide](GUIDE_LINUX.md)

---

## 4. Normal Mode vs. DJ Mix Mode

At the top-left of the Music section, switch anytime between:
- **♪ Normal Mode:** Clean, distraction-free single-deck player for everyday music + soundboard use.
- **🎛 DJ Mix Mode:** Expands into the **Side-by-Side Deck A | Deck B** dual DJ console with:
  - **Drag & Drop:** Grab any track from Search, Liked Songs, or Playlists and drop it directly onto **Deck A** or **Deck B**.
  - **Private Headphone CUE vs. ON AIR:** Keep Deck B on **CUE (Private)** to preview & cue your drop in headphones while Deck A plays live to Discord. Flip Deck B to **ON AIR** when ready!
  - **One-Click Smooth Crossfade:** Click **`◄ A (3s)`**, **`50/50`**, or **`B ► (3s)`** for hands-free 3-second transitions, or drag the crossfader manually.
  - **DJ Timestamps & CUE Points:** Nudge `-10s / -5s / +5s / +10s`, type `mm:ss` to jump instantly, and save/jump to your drop with **`SET CUE` / `▶ CUE`**.

---

## 5. Auto-DJ Playlist Mixer (BPM Beatmatch & Pitch Glide)

1. Open **Liked Songs** or any **Spotify Playlist**.
2. Click **`🎛 Auto-Mix Playlist`** next to *Play All*.
3. Soundpad Studio automatically:
   - Opens **DJ Mix Mode** and starts Track #1 on **Deck A**.
   - With 10 seconds remaining (or immediately when you click **`⏭ Mix Next`**), loads Track #2 on **Deck B**.
   - Estimates both tracks' **BPM** and pitch-matches the incoming track (`-3.5` to `+3.5 st`) so the tempos lock together.
   - Performs a smooth **6-second crossfade** while gliding the incoming track's pitch gently back to `0.0 st`.

---

## 6. Live Mix Recorder & Animated DJ Mix Video Export (`9:16` & `16:9`)

Inside **DJ Mix Mode**, right below the Crossfader:
1. Choose **`MP3`** or **`WAV`**, and optionally check **`+ Mic`** to include your processed voice FX.
2. Click **`● REC MIX`** to start recording and **`■ STOP`** to finalize. Leading digital silence is automatically trimmed so your mix starts right on the beat, and a `.mixmeta.json` timeline is saved alongside it.
3. Choose **`9:16`** (Reels / TikTok / YouTube Shorts) or **`16:9`** (YouTube / Discord) and click **`🎬 Mix Video`**:
   - **3D Coin-Flip Cover Transition:** As the crossfader moves from Deck A to Deck B, the centered album sleeve flips 180° with a spinning vinyl disc and beat-reactive bounce.
   - **48-Band FFT Spectrum:** Real-time audio-reactive spectrum bars inside a glassmorphism HUD with transition markers.
4. Click **`▶`** when finished to open the rendered MP4 immediately, or **`📁 Folder`** to open `~/Music/SoundpadStudio_Mixes/`.

---

## 7. Streamer Elements: Live OBS / SIGIL Overlay & SheekBot

Switch to the **`📺 Streamer Elements`** tab at the top of the studio:
- **Live Stream Overlay (`http://127.0.0.1:18492/overlay`):**
  - Add as a **Browser Source** (`600 × 170`, `60 FPS`, transparent background) in **OBS Studio** or **SIGIL**.
  - Displays the spinning vinyl, beat-reactive bouncing album art, live 3D coin-flip when crossfading Deck A → Deck B, and an audio-reactive spectrum bar.
  - Append `?bg=dark&always=1` to preview in any browser.
- **SheekBot Live Stream Integration (Twitch / Kick / YouTube):**
  - Open **Settings → Integrations**, enter your listen-only SheekBot **app token (`sbk_...`)**, and click **Save & Verify**.
  - Click **Import Sounds** to download and cache SheekBot's 72 built-in alert sounds locally for `!pad <name>`.
  - Viewers can trigger `!pad <sound>` and `!fx <preset>` live via SSE without opening any router ports.

---

## 7. Live Mic FX (20 Presets) & Music FX (14 Presets)

- **20 Mic FX Presets:** `Clean`, `Studio Reverb`, `Bath Echo`, `Police Radio`, `Megaphone`, `Toaster`, `Robot`, `Alien`, `Deep Voice`, `Demon`, `Chipmunk`, `Helium`, `Cave`, `Stadium`, `Darth Vader`, `Ghost`, `Telephone`, `Giant / Titan`, `Cyberpunk`, `Podcast Pro`.
- **14 Music FX Presets:** `Clean`, `Slowed + Reverb`, `Nightcore`, `Bass Boost`, `Underwater`, `8D Audio`, `Lo-Fi Radio`, `Concert Hall`, `Vaporwave`, `Outside Club`, `Psychedelic`, `Mega Bass`, `Vintage Phone`, `Cathedral`.

---

## 8. Soundpad Board & Hotkeys

- Drag & drop `.mp3`, `.wav`, `.ogg`, `.flac`, `.m4a`, or video files (`.mp4`, `.mov`, `.mkv`, `.webm` auto-extracted via FFmpeg).
- Click the pencil icon to **rename** any clip inline.
- Click **Set Key** and press any keyboard key to bind a hotkey (`Backspace` clears, `Esc` cancels).
- **3-Second Repeat-to-Stop:** Pressing the same clip again within 3 seconds stops it instead of double-playing.

---

## 9. Settings, Spotify API & Engine Logs

![Soundpad Studio Settings Modal](screenshots/settings-modal.png)

- Enter your optional Spotify Developer **Client ID** & **Client Secret** here to load Liked Songs and Playlists. Keys are stored only in your local gitignored `config.json` (`0600` permissions).
- Use **Live Engine Logs** to inspect device sample rates, stream status, and Auto-DJ transitions.

---

## 10. Video Walkthrough & Demo Clips

> *Video demos are being recorded and will be linked here once published on YouTube/GitHub Releases.*
>
> **Planned Demo Videos:**
> 1. *60-Second One-Click Setup & Discord Routing (macOS / Windows / Linux)*
> 2. *DJ Mix Mode: CUE Preview → ON AIR Drop + Auto-DJ BPM Beatmatching*
> 3. *20 Live Voice Changer FX & 14 Music FX Showcase*
