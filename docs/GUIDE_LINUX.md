# Linux Setup Guide — byk1lla Soundpad Studio

> **Platform Note:** The real-time audio engine (`engine_server.py` — mixer, Pedalboard DSP, Live Mic FX, Live Music FX, Soundpad, Spotify/YouTube streaming, and REST API on `127.0.0.1:18492`) runs natively on Linux with **PipeWire** or **PulseAudio**.
> The desktop GUI (`SwiftApp/SoundpadStudio.swift`) is macOS SwiftUI-native; on Linux you run `engine_server.py` and control it via its local REST API (`http://127.0.0.1:18492`) or keybind scripts (`curl` + your window manager / DE hotkeys).

---

## 1. Install System Dependencies

### Ubuntu / Debian
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip ffmpeg libportaudio2 libsndfile1 pulseaudio-utils
```

### Arch / Manjaro
```bash
sudo pacman -S --needed python ffmpeg portaudio libsndfile libpulse
```

### Fedora
```bash
sudo dnf install -y python3 ffmpeg portaudio libsndfile pulseaudio-utils
```

---

## 2. Create a Virtual Microphone Sink (PipeWire / PulseAudio)

Create a virtual audio cable so Soundpad Studio can send your **Mic + Mic FX + Music + Soundpad** mix into Discord:

```bash
pactl load-module module-null-sink \
  sink_name=soundpad_send \
  sink_properties=device.description="Soundpad_SEND" \
  rate=44100 channels=2
```

*(PipeWire supports `pactl` via `pipewire-pulse`. To make this persistent across reboots on PipeWire, add a `libpipewire-module-combine-stream` or null-sink config under `~/.config/pipewire/pipewire.conf.d/`.)*

This creates:
- Output sink: **`Soundpad_SEND`** (select as `send_device` in Soundpad Studio)
- Virtual mic source: **`Monitor of Soundpad_SEND`** (select as Input Device in Discord)

---

## 3. Clone & Install Python Engine

```bash
git clone https://github.com/byk1lla/soundpad-studio.git ~/soundpad
cd ~/soundpad
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp config.example.json config.json
```

---

## 4. Find Device Indices & Configure `config.json`

```bash
~/soundpad/.venv/bin/python3 -c "import sounddevice as sd; print(sd.query_devices())"
```

Edit `~/soundpad/config.json`:
- `out_device`: Your headphones / default sink index
- `send_device`: `Soundpad_SEND` (or `pulse` / `pipewire` routed via `pavucontrol`)
- `mic_device`: Your hardware microphone index
- Optional: set `spotify_client_id` & `spotify_client_secret` (or export them as env vars).

> **Tip:** With `pavucontrol`, you can also visually route `python3`'s two playback streams — one to your headphones and one to `Soundpad_SEND`!

---

## 5. Configure Discord on Linux

1. Open **Discord → Settings → Voice & Video**.
2. Set **Input Device** to **`Monitor of Soundpad_SEND`**.
3. Set **Output Device** to your real headphones.
4. Disable **Noise Suppression** / **Echo Cancellation** if you want clean music & clips.

---

## 6. Run the Engine & Control via API / Hotkeys

```bash
cd ~/soundpad
./.venv/bin/python3 -u engine_server.py
```

Example `curl` commands (bind these to GNOME / KDE / Hyprland / i3 shortcuts!):

```bash
# Check status
curl -s http://127.0.0.1:18492/state | jq '.status, .music_status, .levels'

# Play a song
curl -s -X POST http://127.0.0.1:18492/play_track \
  -H 'Content-Type: application/json' \
  -d '{"title":"Instant Crush","artist":"Daft Punk"}'

# Switch Music FX preset (slowed_reverb, nightcore, bass_boost, underwater, 8d_audio, lofi_radio, concert, clean)
curl -s -X POST http://127.0.0.1:18492/music_preset \
  -H 'Content-Type: application/json' \
  -d '{"preset":"8d_audio"}'

# Switch Mic FX preset (demon, robot, alien, radio, megaphone, hamam, cave, stadium, clean, ...)
curl -s -X POST http://127.0.0.1:18492/mic_preset \
  -H 'Content-Type: application/json' \
  -d '{"preset":"radio"}'

# Play a soundpad clip from ~/soundpad/sounds/
curl -s -X POST http://127.0.0.1:18492/play \
  -H 'Content-Type: application/json' \
  -d '{"filename":"horn.mp3"}'

# Mute everything
curl -s -X POST http://127.0.0.1:18492/stop_all -H 'Content-Type: application/json' -d '{}'
```
