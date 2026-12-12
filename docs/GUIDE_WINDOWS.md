# Windows 10 / 11 Setup Guide — byk1lla Soundpad Studio

> **Platform Note:** The real-time audio engine (`engine_server.py` — mixer, Pedalboard DSP, Live Mic FX, Live Music FX, Soundpad, Spotify/YouTube streaming, and REST API on `127.0.0.1:18492`) is **100% cross-platform Python** and runs natively on Windows.
> The desktop GUI (`SwiftApp/SoundpadStudio.swift`) is macOS SwiftUI-native; on Windows you run `engine_server.py` and control it via its local REST API (`http://127.0.0.1:18492`) or any HTTP/StreamDeck/shortcut client.

---

## 1. Prerequisites

1. **Python 3.10+** — Download from [python.org](https://www.python.org/downloads/) (check **"Add Python to PATH"** during install).
2. **FFmpeg** — Install via `winget`:
   ```powershell
   winget install Gyan.FFmpeg
   ```
   *(Restart PowerShell after installing so `ffmpeg` is in `PATH`.)*
3. **VB-Audio Virtual Cable** (free virtual audio loopback device):
   - Download from [vb-audio.com/Cable](https://vb-audio.com/Cable/).
   - Extract the ZIP, right-click **`VBCABLE_Setup_x64.exe`** → **Run as Administrator** → Install Driver → Reboot.

---

## 2. Clone & Install Dependencies

Open **PowerShell**:

```powershell
git clone https://github.com/byk1lla/soundpad-studio.git $HOME\soundpad
cd $HOME\soundpad
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
Copy-Item config.example.json config.json
```

---

## 3. Find Your Audio Device Indices

Run this one-liner to list all Windows audio inputs and outputs with their device index:

```powershell
.\.venv\Scripts\python.exe -c "import sounddevice as sd; print(sd.query_devices())"
```

Look for:
- **`out_device`**: Your headphones / speakers (WASAPI or DirectSound output)
- **`send_device`**: `CABLE Input (VB-Audio Virtual Cable)`
- **`mic_device`**: Your real microphone
- **`bh_device`**: `CABLE Output (VB-Audio Virtual Cable)` (optional; keep `bh_gain: 0.0` if unused)

Update those numbers in `config.json` (and optionally add your Spotify `spotify_client_id` & `spotify_client_secret`).

---

## 4. Configure Windows & Discord

1. **Windows Sound Settings:** Right-click speaker icon → *Sound settings* → *More sound settings*:
   - Under **Playback** → `CABLE Input` → *Properties → Advanced* → set format to **2 channel, 16/24 bit, 44100 Hz**.
   - Under **Recording** → `CABLE Output` → *Properties → Advanced* → set format to **2 channel, 16/24 bit, 44100 Hz**.
   - Match your headphones and microphone to **44100 Hz** as well.
2. **Discord → Settings → Voice & Video:**
   - **Input Device:** `CABLE Output (VB-Audio Virtual Cable)`
   - **Output Device:** Your real headphones
   - Turn off **Krisp / Noise Suppression** if you want clean music & soundpad audio in voice chat.

---

## 5. Run the Audio Engine

```powershell
cd $HOME\soundpad
.\.venv\Scripts\python.exe -u engine_server.py
```

You should see:
```text
byk1lla Audio Engine 127.0.0.1:18492 aktif
```

### Quick Control Examples (PowerShell)

```powershell
# Check engine state & live levels
Invoke-RestMethod http://127.0.0.1:18492/state

# Search & play a track
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:18492/play_track -ContentType "application/json" -Body '{"title":"Never Gonna Give You Up","artist":"Rick Astley"}'

# Apply Music FX preset (slowed_reverb, nightcore, bass_boost, underwater, 8d_audio, lofi_radio, concert, clean)
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:18492/music_preset -ContentType "application/json" -Body '{"preset":"slowed_reverb"}'

# Apply Mic FX preset (clean, studio_reverb, hamam, radio, megaphone, toaster, robot, alien, deep, demon, chipmunk, helium, cave, stadium)
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:18492/mic_preset -ContentType "application/json" -Body '{"preset":"demon"}'

# Trigger a soundpad clip from sounds/
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:18492/play -ContentType "application/json" -Body '{"filename":"clip.mp3"}'

# Mute all
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:18492/stop_all -ContentType "application/json" -Body '{}'
```
