# Support — Soundpad Studio

Need help setting up virtual audio cables, troubleshooting playback, or reporting an issue? Here is where to get help.

---

## 1. Platform Setup Guides

Before opening an issue, please check the step-by-step guide for your operating system:

- **macOS (BlackHole 2ch + SwiftUI App):** [docs/GUIDE_MACOS.md](docs/GUIDE_MACOS.md)
- **Windows (VB-Cable + WASAPI/DirectSound):** [docs/GUIDE_WINDOWS.md](docs/GUIDE_WINDOWS.md)
- **Linux (PipeWire / PulseAudio Null Sink):** [docs/GUIDE_LINUX.md](docs/GUIDE_LINUX.md)
- **Türkçe Kurulum Rehberi:** [README.tr.md](README.tr.md)

---

## 2. Quick Troubleshooting Tips

- **No audio in Discord / Roblox / OBS:**
  1. Click **Auto-Setup** in the studio header (or run `POST /auto_setup`).
  2. Confirm **SEND** is enabled (`ON AIR`) on the active deck or microphone.
  3. Set your game/Discord **Input Device** to your virtual cable (`BlackHole 2ch` on macOS, `CABLE Output` on Windows, or `Monitor of Soundpad_SEND` on Linux).
- **Check Live Engine Logs:** Open **Settings → Live Engine Logs** inside the app to see device sample rates, stream errors, or `yt-dlp`/`ffmpeg` messages.
- **Reset Audio Streams:** If you plugged in new headphones or a USB mic, click **Reset Audio Streams** in Settings.

---

## 3. Reporting Bugs & Requesting Features

- **Bug Reports:** [Open a Bug Report](https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=bug_report.md)
- **Feature Requests & Ideas:** [Open a Feature Request](https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=feature_request.md)
- **Security Vulnerabilities:** Do **not** open a public issue. Follow [SECURITY.md](SECURITY.md).

---

## 4. Community & Maintenance Note

Soundpad Studio is a free, open-source project licensed under **GPL-3.0**. Support is provided on a best-effort basis by maintainers and community contributors. Clear reproduction steps and engine logs help us diagnose issues much faster!
