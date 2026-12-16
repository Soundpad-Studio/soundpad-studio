# Soundpad Studio — Official Website

Static landing page and HTML docs for **Soundpad Studio**. No build step.

## Preview Locally

```bash
cd /path/to/soundpad-studio
python3 -m http.server 8080
# Open http://127.0.0.1:8080/website/ in your browser
```

## Feature pages

`dj-mixer.html`, `mic-effects.html` and the other feature pages are plain HTML. Their Turkish versions are in `tr/`. Change both languages together.

The before/after clips in `assets/demos/` are made with the engine's own effect code. After changing a preset, render them again from the repository root:

```bash
.venv/bin/python website/make_demos.py
```

## Deploying

The live site, https://soundpad-studio.github.io/, is served from a **separate repository**: [`Soundpad-Studio/soundpad-studio.github.io`](https://github.com/Soundpad-Studio/soundpad-studio.github.io) (GitHub Pages via GitHub Actions, `main` branch). Nothing deploys automatically from this folder. Copy its contents to the root of that repository, keep that repository's `.github/` and `.nojekyll`, then push.
