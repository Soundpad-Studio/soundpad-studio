# Soundpad Studio — Open Source Launch, Branding & Community Growth Kit

This document outlines the branding metadata, international community launch strategy, content ideas, and optional sustainability model for **Soundpad Studio**. Nothing in this document has been published automatically; every external action requires explicit owner approval.

---

## 1. Product Positioning & GitHub Metadata

- **Product Name:** `Soundpad Studio`
- **Tagline:** `Soundpad Studio — Open-source audio control and soundboard studio for desktop.`
- **Suggested GitHub Repository Description:**
  > Open-source desktop audio control, dual-deck DJ mashup mixer (CUE/ON AIR), live voice changer (20 Mic FX + 14 Music FX), and soundboard studio for macOS, Windows, and Linux.
- **Suggested GitHub Topics:**
  `soundboard`, `audio-mixer`, `voice-changer`, `dj-mixer`, `python`, `swiftui`, `macos`, `windows`, `linux`, `discord`, `streaming`, `pedalboard`, `open-source`, `gplv3`
- **Suggested GitHub Issue Labels:**
  `bug`, `enhancement`, `documentation`, `good first issue`, `help wanted`, `security`, `platform: macOS`, `platform: Windows`, `platform: Linux`, `audio-routing`
- **Social Preview Image (1280×640):** Capture a clean side-by-side Deck A / Deck B studio screenshot with the tagline overlay and upload it in **GitHub Repository Settings → Social preview**.

---

## 2. Target Communities & Ethical Launch Drafts

> Always read and respect each community's self-promotion rules before posting. Never fabricate star counts, download numbers, or testimonials.

### Reddit
- **Relevant Subreddits:** `r/opensource`, `r/Python`, `r/macapps`, `r/audioengineering` (technical angle), `r/linux_gaming` / `r/OBS` (once Windows/Linux hardware testing is further validated).
- **Example Draft (for `r/opensource` or `r/macapps`):**
  > **Title:** I built Soundpad Studio — a free, GPL-3.0 open-source desktop soundboard, live voice changer, and dual-deck DJ mixer for Discord/OBS
  >
  > **Body:** I wanted an open-source alternative to paid soundboard/voice-changer apps that also lets me mix two songs live (like a mini DJ mixer with headphone CUE vs. ON AIR mic routing).
  >
  > **What it does today:**
  > - 44.1 kHz dual-bus Python audio mixer (`sounddevice` + `NumPy`) with automatic 48 kHz resampling
  > - Side-by-side Deck A / Deck B DJ mixer with crossfader, CUE points, and private headphone preview
  > - 20 live mic FX + 14 live music FX powered by Spotify Pedalboard
  > - Native macOS 14+ SwiftUI app + cross-platform local Web UI for Windows/Linux
  > - Hardened localhost API (random token, CSRF/Host checks, no app telemetry, GPL-3.0)
  >
  > **Repo:** https://github.com/Soundpad-Studio/soundpad-studio
  > I'd love feedback from anyone willing to test Windows (VB-Cable) or Linux (PipeWire) setups or review the audio engine!

### Hacker News (`Show HN`)
- **Title:** `Show HN: Soundpad Studio – Open-source desktop soundboard, voice FX, and dual-deck DJ mixer`
- **Top Comment Focus:** Explain the architecture (Python 44.1 kHz dual-bus mixer + Spotify Pedalboard DSP + standalone `swiftc` SwiftUI client on macOS + local Web UI for Windows/Linux), the security hardening of the localhost HTTP API, and invite technical feedback on real-time audio reliability.

### Short-Form Video (YouTube Shorts, TikTok, Instagram Reels)
1. **30-Second Mashup Demo:** Drag *Track A* into Deck A (`ON AIR`), drag *Track B* into Deck B (`CUE Only`), line up the drop in headphones, flip Deck B to `ON AIR`, and slide the Crossfader.
2. **Voice Changer Showcase:** Rapid-fire 3-second clips cycling through `Podcast Pro`, `Police Radio`, `Darth Vader`, `Cyberpunk`, and `Cathedral`.
3. **Open-Source Setup in 60 Seconds:** Show `Auto-Setup` routing audio into Discord/OBS without paid subscriptions.

### Long-Form YouTube & Engineering Posts
- **Feature Walkthrough (5–8 min):** Full install + BlackHole/VB-Cable/PipeWire routing guide + DJ mixer demo.
- **Behind-the-Scenes Devlog:** How we solved 48 kHz vs. 44.1 kHz resampling, lock-free/low-latency mixing, and localhost API security (CSRF / DNS rebinding / magic-byte upload checks).

---

## 3. Optional Sustainable Project Model (No Paywalls)

The core application remains **100% free and open source under GNU GPL-3.0** with zero ads, no app telemetry, and zero locked features. Once the project owner decides to enable voluntary funding, optional paths include:

- **GitHub Sponsors** (`.github/FUNDING.yml` — only add after owner approval)
- **Ko-fi / Voluntary Community Donations** for server/testing hardware costs
- **Optional Commercial Services:** Paid technical setup support for streamers/studios, custom integrations, or business sponsorships (credited neutrally without restricting GPL-3.0 rights).
