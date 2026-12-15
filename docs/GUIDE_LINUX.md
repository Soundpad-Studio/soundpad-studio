# Linux Detailed Setup Guide — byk1lla Soundpad Studio

> **Automatic Setup + Full Desktop UI:** `./start_linux.sh` automatically creates the PipeWire/PulseAudio virtual microphone (`Soundpad_SEND`), installs Python dependencies, auto-detects your best **Headphones**, **Microphone**, and **Virtual Sink** (44.1 kHz or 48 kHz automatically!), and opens the full **byk1lla Soundpad Studio** desktop window (`http://127.0.0.1:18492`).

---

## 1. Install System Packages (1 Minute)

### Ubuntu / Debian / Pop!_OS / Mint
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip ffmpeg libportaudio2 libsndfile1 pulseaudio-utils pavucontrol
```

### Arch / Manjaro / EndeavourOS
```bash
sudo pacman -S --needed python ffmpeg portaudio libsndfile libpulse pavucontrol
```

### Fedora
```bash
sudo dnf install -y python3 ffmpeg portaudio libsndfile pulseaudio-utils pavucontrol
```

---

## 2. Download & Launch (One-Click Auto Setup)

Download `Soundpad-Studio-v*-Win-Linux.zip` from [GitHub Releases](https://github.com/Soundpad-Studio/soundpad-studio/releases) or clone:

```bash
git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x start_linux.sh
./start_linux.sh
```

What `start_linux.sh` does automatically:
1. Creates the **`Soundpad_SEND`** virtual microphone sink on PipeWire (`pipewire-pulse`) or PulseAudio via `pactl`.
2. Creates `.venv` and installs all Python audio & DSP packages (`numpy`, `sounddevice`, `soundfile`, `pedalboard`, `spotipy`, `yt-dlp`, `pillow`).
3. Starts `engine_server.py` (which auto-selects your best devices and adapts to 48 kHz / 44.1 kHz streams automatically).
4. Opens the full **byk1lla Soundpad Studio** UI (`http://127.0.0.1:18492`) in a borderless Chrome/Chromium/Brave app window.

> **Tip:** Click **`✨ Auto-Setup Best Devices`** in the **Audio Routing** panel any time you switch headsets or reboot!

---

## 3. Configure Discord / Games / OBS on Linux

1. **In Soundpad Studio → Audio Routing:**
   - **Headphones (OUT):** `pulse` / `pipewire` / `default` (or your hardware headset)
   - **Discord (SEND):** `Soundpad_SEND` (or route the 2nd `python3` playback stream to `Soundpad_SEND` in `pavucontrol` → *Playback* tab!)
   - **Microphone (MIC):** `pulse` / `pipewire` / `default` (or your hardware microphone)
   - Toggle **Send to Discord / SEND line** ON.
2. **In Discord → Settings → Voice & Video:**
   - **Input Device:** **`Monitor of Soundpad_SEND`**
   - **Output Device:** Your real headphones
   - Turn off **Noise Suppression** & **Echo Cancellation** for full-quality music & soundpad clips.

---

## 4. Troubleshooting (Linux)

| Symptom | Cause & Fix |
| :--- | :--- |
| **Soundpad / Mic silent or PortAudio error** | Ensure `libportaudio2` and `libsndfile1` are installed. Click **`✨ Auto-Setup Best Devices`**, or select `pipewire` / `pulse` / `default` as `OUT` and `MIC` (direct ALSA `hw:` devices can be busy if PipeWire/PulseAudio holds them). |
| **Both OUT and SEND play to headphones** | Open **`pavucontrol` → Playback tab**: you will see two `ALSA plug-in [python3]` streams — route the first to your **Headphones** and the second to **`Soundpad_SEND`**! PipeWire remembers this automatically. |
| **Virtual microphone disappeared after reboot** | Running `./start_linux.sh` automatically recreates `Soundpad_SEND`. You can also click **`✨ Auto-Setup Best Devices`** inside the app. |
| **Mic FX not audible to yourself** | Enable **Hear Yourself (Monitor)** in the Live Mic FX card and make sure `Microphone` slider > `0%` and `Noise Gate` = `0%`. |
| **Check live logs** | Click the `⚙` icon in the top bar or run `tail -f /tmp/byk1lla_engine.log`. |
