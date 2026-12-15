# Windows 10 / 11 Detailed Setup Guide — byk1lla Soundpad Studio

> **Automatic Setup + Full Desktop UI:** `start_windows.bat` automatically sets up Python, checks `ffmpeg` & `VB-Cable`, auto-detects your best WASAPI/DirectSound **Headphones**, **Microphone**, and **Virtual Cable**, and opens the full **byk1lla Soundpad Studio** desktop window (`http://127.0.0.1:18492`) in borderless Chrome/Edge app mode.

---

## 1. Prerequisites (2 Minutes)

1. **Python 3.10+:**
   - Download from [python.org/downloads](https://www.python.org/downloads/).
   - **IMPORTANT:** Check **"Add Python to PATH"** at the bottom of the installer.
2. **FFmpeg:**
   - Open PowerShell and run:
     ```powershell
     winget install -e --id Gyan.FFmpeg
     ```
   - Close & reopen PowerShell (or `start_windows.bat` will attempt to install it automatically).
3. **VB-Audio Virtual Cable** *(required to send Mic FX + Music + Soundpad into Discord / Roblox / OBS)*:
   - Download free from [vb-audio.com/Cable](https://vb-audio.com/Cable/).
   - Extract the ZIP → right-click **`VBCABLE_Setup_x64.exe`** → **Run as Administrator** → click **Install Driver** → **Reboot Windows**.

---

## 2. Download & Launch (One-Click Auto Setup)

Download `Soundpad-Studio-v*-Win-Linux.zip` from [GitHub Releases](https://github.com/Soundpad-Studio/soundpad-studio/releases) (or clone the repo):

```powershell
git clone https://github.com/Soundpad-Studio/soundpad-studio.git $HOME\soundpad
cd $HOME\soundpad
```

Double-click **`start_windows.bat`** (or run `.\start_windows.bat` in PowerShell).

What happens automatically:
- Creates `.venv` and installs `numpy`, `sounddevice`, `soundfile`, `pedalboard`, `spotipy`, `yt-dlp`, `pillow`.
- Auto-detects your **real Headphones (`OUT`)**, **real Microphone (`MIC`)**, and **`CABLE Input` (`SEND`)** — filtering out broken Windows `WDM-KS` entries and automatically adapting to **48 kHz or 44.1 kHz** WASAPI devices!
- Opens the full Studio UI window (`http://127.0.0.1:18492`).

> **Tip:** If you plug in a new headset or install VB-Cable later, just click **`✨ Auto-Setup Best Devices`** in the **Audio Routing** panel inside the app!

---

## 3. Configure Discord / Roblox / OBS

1. **In Soundpad Studio → Audio Routing:**
   - **Headphones (OUT):** Your real headset / speakers (prefer `(Windows WASAPI)` or `(Windows DirectSound)`)
   - **Discord (SEND):** `CABLE Input (VB-Audio Virtual Cable)`
   - **Microphone (MIC):** Your real microphone
   - **Send to Discord / SEND line:** ON (`✓ Virtual Cable Ready` green badge)
   - Keep **Virtual Input (`BH_IN`)** gain at **`0%`** unless you specifically route another app into it.
2. **In Discord → Settings → Voice & Video:**
   - **Input Device:** `CABLE Output (VB-Audio Virtual Cable)`
   - **Output Device:** Your real headphones (**NOT** CABLE Input!)
   - Disable **Krisp / Noise Suppression** and **Echo Cancellation** so music & soundpad clips don't get muted by Discord's voice filter.
3. **In Roblox (`Esc` → Settings → Input Device):**
   - Select `CABLE Output (VB-Audio Virtual Cable)`.
   - Keep **Master Output Limiter (Anti-Clip)** ON in Soundpad Studio Settings (`⚙`).

---

## 4. Troubleshooting (Windows)

| Symptom | Cause & Fix |
| :--- | :--- |
| **No sound in headphones / Soundpad silent** | Click **`✨ Auto-Setup Best Devices`** in Audio Routing. Make sure `Headphones (OUT)` is your real headset (WASAPI or DirectSound, not `CABLE Input`) and `Soundpad` gain slider > `0%`. |
| **Mic not working / Mic FX silent** | Open *Windows Settings → Privacy & Security → Microphone* and enable **Let desktop apps access your microphone**. In Soundpad Studio, check `Microphone (MIC)` is your real mic, `Microphone` gain > `0%`, and `Noise Gate` in Settings (`⚙`) is `0%`. Toggle **Hear Yourself (Monitor)** ON to test locally! |
| **Discord / Roblox can't hear Soundpad or Music** | Verify VB-Cable is installed (green `✓ Virtual Cable Ready` badge), `Send to Discord` is ON, `Discord Music` slider > `0%`, and Discord Input Device is **`CABLE Output`**. |
| **Music won't play / "Audio stream not found"** | Make sure `ffmpeg` is in PATH (`ffmpeg -version` in PowerShell) and `.venv\Scripts\yt-dlp.exe` is up to date (`.venv\Scripts\pip install -U yt-dlp`). |
| **Crackling or sample-rate mismatch** | The engine automatically resamples 48 kHz ↔ 44.1 kHz, but for lowest latency set Headphones, Mic, and `CABLE Input`/`CABLE Output` all to **48000 Hz** (or **44100 Hz**) in *Windows Sound Control Panel → Properties → Advanced*. |
