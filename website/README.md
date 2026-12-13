# Soundpad Studio — Official Website (Static Prep)

This folder contains a self-contained static landing page (`index.html` + `styles.css`) for **Soundpad Studio**, ready to be hosted on **GitHub Pages** or any static host once approved by the project owner.

> **Status:** Prepared locally — **not deployed yet**. No custom domain has been assumed or configured.

## Preview Locally

```bash
cd /path/to/soundpad-studio
python3 -m http.server 8080
# Open http://127.0.0.1:8080/website/ in your browser
```

## Deploying to GitHub Pages (When Ready)

1. Copy `docs/screenshots/*.png` into `website/assets/` (or publish from the repository root with a GitHub Pages workflow) so screenshot paths resolve cleanly under a subpath.
2. Enable **GitHub Pages** in Repository Settings → Pages.
