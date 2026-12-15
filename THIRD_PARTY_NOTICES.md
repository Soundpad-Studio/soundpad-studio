# Third-Party Notices & Dependencies

Soundpad Studio is licensed under the **GNU General Public License v3.0 (GPL-3.0)** (see [LICENSE](LICENSE)).

This project depends on the following open-source libraries (installed separately via `requirements.txt` and not vendored inside this repository):

| Package | License | Role in Soundpad Studio | Project URL |
| :--- | :--- | :--- | :--- |
| **NumPy** | BSD-3-Clause | Real-time audio buffer mixing, resampling, DSP math | https://numpy.org |
| **python-sounddevice** | MIT (wraps PortAudio, MIT) | Cross-platform real-time audio input/output streams | https://python-sounddevice.readthedocs.io |
| **PySoundFile** (`soundfile`) | BSD-3-Clause (wraps libsndfile, LGPL-2.1+) | Reading and decoding audio clips | https://github.com/bastibe/python-soundfile |
| **Pedalboard** | **GPL-3.0** (Spotify) | Studio-grade live microphone & music DSP effects | https://github.com/spotify/pedalboard |
| **Spotipy** | MIT | Optional Spotify Web API search, Liked Songs, and playlist loading | https://github.com/spotipy-dev/spotipy |
| **yt-dlp** | Unlicense | Audio stream resolution for playback | https://github.com/yt-dlp/yt-dlp |
| **Pillow** | MIT-CMU (HPND) | Frame rendering for the mix video exporter | https://github.com/python-pillow/Pillow |

---

## Optional External System Tools (User-Installed, Not Bundled)

Soundpad Studio invokes or routes audio through the following external tools when installed by the user on their system:

| Tool | License | Platform | Notes |
| :--- | :--- | :--- | :--- |
| **FFmpeg** | LGPL-2.1+ / GPL-2.0+ (depends on build) | macOS, Windows, Linux | Used for audio/video decoding and streaming |
| **BlackHole 2ch** | GPL-3.0 | macOS | Virtual audio driver for routing to Discord/OBS |
| **VB-Audio Virtual Cable** | Proprietary (Donationware) | Windows | Installed independently by the user; never bundled or redistributed by Soundpad Studio |
| **PipeWire / PulseAudio** | MIT / LGPL-2.1+ | Linux | System audio server used to create the `Soundpad_SEND` virtual sink |

---

## License Compatibility Note

Because Soundpad Studio imports Spotify's **Pedalboard** library (licensed under **GPL-3.0**), releasing Soundpad Studio under **GPL-3.0** ensures full copyleft license compatibility across all Python dependencies while keeping derivative distributions free and open source.

No third-party copyrighted audio files or proprietary binaries are stored or distributed in this repository.
