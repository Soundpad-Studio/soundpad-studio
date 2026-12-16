# macOS Setup Guide — byk1lla Soundpad Studio

> Full native experience: SwiftUI Desktop App + Real-Time Python DSP Audio Engine (`127.0.0.1:18492`) + Apple Media Keys & Now Playing.

---

## 1. Prerequisites

- **macOS 14.0 (Sonoma) or newer** (Apple Silicon & Intel supported)
- **Xcode Command Line Tools** (`swiftc`)
- **Homebrew**
- **Python 3.10+**
- **ffmpeg** and **yt-dlp**
- **BlackHole 2ch** (virtual audio loopback device for Discord / OBS / Zoom)

Install everything via Homebrew:

```bash
xcode-select --install
brew install python ffmpeg blackhole-2ch
```

> After installing `blackhole-2ch`, restart CoreAudio so macOS detects the virtual device:
> ```bash
> sudo killall coreaudiod
> ```

---

## 2. Clone & Build

```bash
git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x build.sh
./build.sh
```

`build.sh` automatically:
1. Creates `.venv` and installs `requirements.txt` (`numpy`, `sounddevice`, `soundfile`, `pedalboard`, `spotipy`, `yt-dlp`, `pillow`).
2. Verifies `engine_server.py` syntax.
3. Builds `~/Applications/byk1lla Soundpad Studio.app` using `swiftc -O -framework MediaPlayer`.
4. Creates `config.json` from `config.example.json` if missing.

Launch the app:

```bash
open ~/Applications/"byk1lla Soundpad Studio.app"
```

The SwiftUI app automatically starts `engine_server.py` on `http://127.0.0.1:18492` if it is not already running.

### Downloaded the zip instead?

1. Unzip the whole archive into a folder you will keep. The app and the audio engine are in the same folder and need each other.
2. Open Terminal in that folder and run `bash install_macos.sh`. It installs the Python packages and builds the app on your Mac, so macOS shows no warning for it.

If you open the app from the zip directly, macOS blocks it, because it is not notarized by Apple:

1. In the warning, click **Done**. Do not move the app to the Trash.
2. Open **System Settings > Privacy & Security** and scroll down to the **Security** section.
3. Next to the app name, click **Open Anyway** and confirm with your password.

The app looks for the engine next to itself, then in the folder it was installed from, then in `~/soundpad`. If there is none, its window tells you what to do.

---

## 3. Audio Routing & Discord Setup

### Step A — Lock Sample Rate to 44.1 kHz
Open **Audio MIDI Setup** (`/System/Applications/Utilities/Audio MIDI Setup.app`) and make sure your **Headphones**, **Microphone**, and **BlackHole 2ch** are all set to **44,100 Hz**.

### Step B — Configure Routing Inside Soundpad Studio
In the **Audio Routing** panel:
- **Headphones (OUT):** Your headphones / speakers (e.g., AirPods, External Headphones, MacBook Speakers)
- **Discord (SEND):** `BlackHole 2ch`
- **Virtual Input (BH_IN):** `BlackHole 2ch` (keep `BH_IN` gain at `0%` if `SEND` is also `BlackHole 2ch` to prevent feedback)
- **Microphone (MIC):** Your real microphone
- Toggle **Broadcast (SEND)** ON.

### Step C — Configure Discord
1. Open **Discord → Settings → Voice & Video**.
2. Set **Input Device** to **`BlackHole 2ch`**.
3. Set **Output Device** to your real headphones (NOT BlackHole).
4. Recommended: disable **Echo Cancellation** and **Noise Suppression (Krisp)** if you want music & soundpad clips to sound full-bandwidth to friends.

---

## 4. Spotify Integration (Optional)

You can search & play tracks via YouTube/SoundCloud without Spotify, or connect your Spotify account to browse **Liked Songs**, **My Playlists**, and **Follow External Spotify**:

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) and create an app.
2. Add Redirect URI: `http://127.0.0.1:8888/callback`
3. Copy your **Client ID** and **Client Secret** into `~/soundpad/config.json`:
   ```json
   {
     "spotify_client_id": "YOUR_CLIENT_ID",
     "spotify_client_secret": "YOUR_CLIENT_SECRET",
     "spotify_redirect_uri": "http://127.0.0.1:8888/callback"
   }
   ```
   *(Alternatively, export `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET` environment variables.)*
4. Restart the engine from the **Settings (`⚙`)** modal inside the app.

---

## 5. macOS Media Keys & Shortcuts

- **F7 / F8 / F9** (and AirPods tap controls) control Previous / Play-Pause / Next Track natively via `MediaPlayer`.
- **Control Center → Now Playing** displays track title, artist, album art, progress bar, and seek controls.
- **`Esc`** inside the app immediately mutes all soundpad clips and music.
- Custom single-key hotkeys can be assigned per soundpad clip.

---

## Troubleshooting

- **Microphone permission denied:** Go to *System Settings → Privacy & Security → Microphone* and allow `byk1lla Soundpad Studio` (and Terminal if running `engine_server.py` manually).
- **Check live logs:** Click the `⚙` icon in the top bar or run `tail -f /tmp/byk1lla_engine.log`.
- **Test engine API:** `curl -s http://127.0.0.1:18492/state`
