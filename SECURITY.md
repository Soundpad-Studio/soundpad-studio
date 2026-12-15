# Security Policy

## Supported Versions

Security updates are provided for the latest release on the `main` branch.

| Version | Supported |
| :--- | :---: |
| `1.7.x` (latest) | Yes |
| `< 1.7.0` | No — please upgrade to the latest release |

---

## Security Architecture Overview

Soundpad Studio runs a local HTTP server bound strictly to `127.0.0.1:18492` (`engine_server.py`). To protect users against unauthorized local web requests (CSRF, DNS rebinding) and file system abuse, v1.5.0+ enforces:

- **Per-installation random API token** stored at `~/.byk1lla_api_token` with `0600` permissions.
- **Authenticated `POST` endpoints** via `X-Studio-Token` header (native app) or `HttpOnly; SameSite=Strict` `sp_session` cookie (Web UI).
- **Host, Origin, and Referer validation** restricted to loopback addresses.
- **Request size caps** (`1 MiB` JSON, `32 MiB` uploads) and strict `Content-Type` validation.
- **Media format verification** (magic-byte checks), path traversal containment (`realpath`), non-overwriting unique filenames, and atomic config/media writes (`0600`).
- **Local-only credential storage** for optional Spotify API keys in gitignored `config.json` (`0600`), never returned by `/state`.

---

## Privacy: App vs. Website

- **The app** sends no telemetry or usage analytics. It goes online only for features such as Spotify / YouTube / SoundCloud search and playback, cover art, SheekBot and the GitHub update check.
- **The website** (`soundpad-studio.github.io`) uses **Cloudflare Web Analytics** for aggregate page-view statistics. It also loads fonts from Google Fonts and scripts from jsDelivr, and asks the GitHub API for the latest macOS download.

---

## Reporting a Vulnerability

**Please do NOT report security vulnerabilities through public GitHub issues.**

If you discover a security vulnerability in Soundpad Studio:

1. Use **GitHub Private Vulnerability Reporting** on the repository's **Security** tab (`Security → Advisories → Report a vulnerability`), if enabled.
2. If private advisories are unavailable, open a minimal issue titled `[Security] Request private contact` **without** disclosing exploit details, and the maintainer will arrange a private channel.

### What to Include
- Description of the vulnerability and potential impact
- Affected component/file (e.g., `engine_server.py`, `SwiftApp/SoundpadStudio.swift`, `web/index.html`, updater)
- Step-by-step reproduction steps or proof-of-concept
- Affected OS and Soundpad Studio version

### Response Expectations
- Maintainers aim to acknowledge security reports promptly and coordinate a fix before public disclosure.
- Once resolved, a patched release will be published with credit to the reporter (unless anonymity is requested).
