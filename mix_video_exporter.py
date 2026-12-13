"""Animated DJ Mix Video Exporter for Soundpad Studio.

Renders MP4 videos (9:16 vertical or 16:9 landscape) from recorded audio mixes
with beat-reactive album art, spinning vinyl, smooth Deck A -> Deck B cover
transitions, 48-band FFT spectrum visualizer, and DJ HUD.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import threading
import urllib.request
from io import BytesIO
from typing import Callable, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


def _find_font(bold: bool = False) -> Optional[str]:
    candidates = [
        "/System/Library/Fonts/SFNS.ttf",
        "/System/Library/Fonts/Avenir Next.ttc",
        "/System/Library/Fonts/HelveticaNeue.ttc",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "C:\\Windows\\Fonts\\segoeuib.ttf" if bold else "C:\\Windows\\Fonts\\segoeui.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf" if bold else "C:\\Windows\\Fonts\\arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = _find_font(bold=bold)
    if path:
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def _truncate_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    if draw.textlength(text, font=font) <= max_width:
        return text
    ell = "..."
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if draw.textlength(text[:mid] + ell, font=font) <= max_width:
            lo = mid
        else:
            hi = mid - 1
    return (text[:lo].rstrip() + ell) if lo > 0 else ell


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int, max_lines: int = 2) -> list[str]:
    words = (text or "").strip().split()
    if not words:
        return [""]
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = cur + " " + w
        if draw.textlength(cand, font=font) <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) == max_lines - 1:
                break
    idx_used = sum(len(l.split()) for l in lines)
    rem = " ".join(words[idx_used:])
    if rem:
        lines.append(_truncate_text(draw, rem, font, max_width))
    elif len(lines) < max_lines:
        lines.append(_truncate_text(draw, cur, font, max_width))
    return lines[:max_lines]


def _fmt_time(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60}:{s % 60:02d}"


def _smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def _extract_accent_color(img: Image.Image, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    """Pick a vivid accent color from album art."""
    try:
        small = img.convert("RGB").resize((32, 32), Image.Resampling.BILINEAR)
        arr = np.asarray(small, dtype=np.float32).reshape(-1, 3)
        mx = arr.max(axis=1)
        mn = arr.min(axis=1)
        sat = (mx - mn) / (mx + 1e-5)
        lum = mx / 255.0
        score = sat * 2.0 + np.clip(lum, 0.2, 0.9) - np.abs(lum - 0.6)
        best = arr[int(np.argmax(score))]
        r, g, b = int(best[0]), int(best[1]), int(best[2])
        # Boost slightly so dark covers still glow nicely
        if max(r, g, b) < 110:
            scale = 150.0 / max(1, max(r, g, b))
            r = min(255, int(r * scale))
            g = min(255, int(g * scale))
            b = min(255, int(b * scale))
        return (r, g, b)
    except Exception:
        return fallback


def _make_fallback_cover(accent: tuple[int, int, int], label: str) -> Image.Image:
    size = 600
    img = Image.new("RGB", (size, size), (18, 22, 32))
    draw = ImageDraw.Draw(img)
    for i in range(size):
        t = i / float(size)
        c = _lerp_color((16, 20, 30), accent, 0.45 * (1.0 - t) + 0.15)
        draw.line([(0, i), (size, i)], fill=c)
    draw.ellipse([120, 120, 480, 480], outline=accent, width=6)
    draw.ellipse([245, 245, 355, 355], fill=(16, 20, 30), outline=accent, width=4)
    font = _load_font(84, bold=True)
    tw = draw.textlength(label, font=font)
    draw.text(((size - tw) / 2, size / 2 - 48), label, font=font, fill=(245, 248, 255))
    return img


def _load_cover_image(art_url: str, fallback_accent: tuple[int, int, int], label: str) -> Image.Image:
    url = (art_url or "").strip()
    if url.startswith(("http://", "https://")):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SoundpadStudio/1.6.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                raw = r.read(8 * 1024 * 1024)
            im = Image.open(BytesIO(raw)).convert("RGB")
            return im
        except Exception:
            pass
    elif url and os.path.exists(url):
        try:
            return Image.open(url).convert("RGB")
        except Exception:
            pass
    return _make_fallback_cover(fallback_accent, label)


def _load_studio_logo(size: int) -> Image.Image:
    """Load assets/soundpad_logo.png with rounded squircle corners, or render a crisp vector fallback."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    logo_path = os.path.join(base_dir, "assets", "soundpad_logo.png")
    im = None
    if os.path.exists(logo_path):
        try:
            im = Image.open(logo_path).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
        except Exception:
            im = None
    if im is None:
        im = Image.new("RGBA", (size, size), (12, 16, 28, 255))
        d = ImageDraw.Draw(im)
        cols = [(34, 211, 138, 255), (34, 211, 238, 255), (168, 85, 247, 255)]
        bar_hs = [0.46, 0.72, 0.56]
        bw = max(4, int(size * 0.14))
        gap = max(3, int(size * 0.08))
        total_w = bw * 3 + gap * 2
        x0 = (size - total_w) // 2
        for idx, (col, hf) in enumerate(zip(cols, bar_hs)):
            bh = int(size * hf)
            bx = x0 + idx * (bw + gap)
            by = (size - bh) // 2
            d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bw // 2, fill=col)

    rad = max(6, int(size * 0.22))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=rad, fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    ImageDraw.Draw(out).rounded_rectangle([1, 1, size - 2, size - 2], radius=rad, outline=(255, 255, 255, 72), width=2)
    return out


def _prepare_cover_card(img: Image.Image, card_size: int, radius: int) -> Image.Image:
    """Square-crop cover art, round corners, and add soft 3D drop shadow + glass rim."""
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    sq = img.crop((left, top, left + side, top + side)).resize((card_size, card_size), Image.Resampling.LANCZOS)

    mask = Image.new("L", (card_size, card_size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, card_size - 1, card_size - 1], radius=radius, fill=255)

    pad = 24
    full_sz = card_size + pad * 2
    card = Image.new("RGBA", (full_sz, full_sz), (0, 0, 0, 0))

    # Soft shadow layer
    shadow = Image.new("RGBA", (full_sz, full_sz), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.rounded_rectangle([pad, pad + 8, pad + card_size - 1, pad + card_size + 7], radius=radius, fill=(0, 0, 0, 165))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=16))
    card.alpha_composite(shadow)

    # Art layer
    art_rgba = Image.new("RGBA", (card_size, card_size), (0, 0, 0, 0))
    art_rgba.paste(sq.convert("RGBA"), (0, 0), mask)
    ImageDraw.Draw(art_rgba).rounded_rectangle([1, 1, card_size - 2, card_size - 2], radius=radius, outline=(255, 255, 255, 72), width=2)
    card.alpha_composite(art_rgba, (pad, pad))
    return card


def _prepare_vinyl_disc(cover_img: Image.Image, disc_size: int) -> Image.Image:
    """Create a sleek vinyl record with center label taken from the track's cover art."""
    disc = Image.new("RGBA", (disc_size, disc_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(disc)
    cx = cy = disc_size // 2
    r_outer = disc_size // 2 - 2

    # Dark vinyl body
    draw.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], fill=(14, 15, 20, 248), outline=(255, 255, 255, 34), width=2)
    # Grooves
    for frac in (0.90, 0.82, 0.74, 0.66, 0.58, 0.50):
        rg = int(r_outer * frac)
        draw.ellipse([cx - rg, cy - rg, cx + rg, cy + rg], outline=(255, 255, 255, 20), width=2)

    # Center art label
    r_lbl = int(r_outer * 0.36)
    lbl_sz = r_lbl * 2
    lbl_sq = cover_img.resize((lbl_sz, lbl_sz), Image.Resampling.LANCZOS).convert("RGBA")
    lmask = Image.new("L", (lbl_sz, lbl_sz), 0)
    ImageDraw.Draw(lmask).ellipse([0, 0, lbl_sz - 1, lbl_sz - 1], fill=255)
    disc.paste(lbl_sq, (cx - r_lbl, cy - r_lbl), lmask)

    # Spindle hole
    r_hole = max(8, int(r_outer * 0.055))
    draw.ellipse([cx - r_hole, cy - r_hole, cx + r_hole, cy + r_hole], fill=(12, 14, 20, 255), outline=(255, 255, 255, 90), width=2)
    return disc


def _prepare_ambient_bg(cover_img: Image.Image, width: int, height: int) -> Image.Image:
    """Create a dark, rich, blurred ambient backdrop from album art."""
    w, h = cover_img.size
    target_ratio = width / float(height)
    cur_ratio = w / float(h)
    if cur_ratio > target_ratio:
        nw = int(h * target_ratio)
        left = (w - nw) // 2
        cropped = cover_img.crop((left, 0, left + nw, h))
    else:
        nh = int(w / target_ratio)
        top = (h - nh) // 2
        cropped = cover_img.crop((0, top, w, top + nh))

    small = cropped.resize((max(160, width // 4), max(160, height // 4)), Image.Resampling.BILINEAR)
    blurred = small.filter(ImageFilter.GaussianBlur(radius=26))
    blurred = ImageEnhance.Brightness(blurred).enhance(0.42)
    blurred = ImageEnhance.Color(blurred).enhance(1.35)
    bg = blurred.resize((width, height), Image.Resampling.BILINEAR).convert("RGBA")

    # Vertical gradient vignette for legibility
    grad = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y in range(0, height, 4):
        yf = y / float(height)
        # Darker at top & bottom, slightly open in middle
        alpha = int(115 + 75 * abs(yf - 0.45))
        alpha = max(80, min(215, alpha))
        gdraw.rectangle([0, y, width, min(height, y + 4)], fill=(8, 10, 18, alpha))
    bg.alpha_composite(grad)
    return bg.convert("RGB")


def _analyze_audio(audio_path: str, ffmpeg_bin: str, fps: int = 30, num_bars: int = 48):
    """Decode audio to mono 22050 Hz PCM and compute per-frame FFT spectrum + bass envelope."""
    sr = 22050
    cmd = [
        ffmpeg_bin, "-v", "error",
        "-i", audio_path,
        "-ac", "1", "-ar", str(sr),
        "-f", "f32le", "-",
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    if res.returncode != 0 or not res.stdout:
        raise RuntimeError(f"Audio decode failed: {res.stderr.decode('utf-8', errors='replace')[:200]}")

    samples = np.frombuffer(res.stdout, dtype=np.float32)
    # Trim leading silence (>= 0.25s) so video audio & spectrum start immediately on the first beat
    trim_start_sec = 0.0
    nz = np.where(np.abs(samples) > 0.002)[0]
    if len(nz) > 0:
        first_idx = max(0, int(nz[0]) - int(0.05 * sr))
        if first_idx / float(sr) >= 0.25 and (len(samples) - first_idx) > sr * 0.3:
            trim_start_sec = round(first_idx / float(sr), 4)
            samples = samples[first_idx:]

    duration = len(samples) / float(sr)
    if duration < 0.2:
        raise RuntimeError("Audio file is too short to export video")

    total_frames = max(1, int(math.ceil(duration * fps)))
    win_size = 2048
    hann = np.hanning(win_size).astype(np.float32)
    freqs = np.fft.rfftfreq(win_size, d=1.0 / sr)
    bar_freqs = np.geomspace(50.0, 9000.0, num_bars)
    bass_mask = (freqs >= 35.0) & (freqs <= 165.0)

    bars = np.zeros((total_frames, num_bars), dtype=np.float32)
    bass = np.zeros(total_frames, dtype=np.float32)

    # Slight treble tilt so hi-hats & vocals animate the right side of the spectrum as strongly as bass
    tilt = np.linspace(0.85, 2.2, num_bars, dtype=np.float32)

    for f_idx in range(total_frames):
        center = int((f_idx / float(fps)) * sr)
        start = max(0, center - win_size // 2)
        chunk = samples[start:start + win_size]
        if len(chunk) < win_size:
            chunk = np.pad(chunk, (0, win_size - len(chunk)))
        spec = np.abs(np.fft.rfft(chunk * hann)) / (win_size * 0.25)
        bass[f_idx] = float(np.mean(spec[bass_mask])) if np.any(bass_mask) else 0.0
        bars[f_idx] = np.interp(bar_freqs, freqs, spec) * tilt

    # Log compression + adaptive normalization + temporal smoothing
    bars = np.log1p(bars * 18.0)
    p97 = float(np.percentile(bars, 97)) if bars.size else 1.0
    bars = np.clip(bars / max(0.35, p97), 0.0, 1.0)
    for f_idx in range(1, total_frames):
        bars[f_idx] = np.maximum(bars[f_idx], bars[f_idx - 1] * 0.68)

    bass = np.log1p(bass * 12.0)
    bp95 = float(np.percentile(bass, 95)) if bass.size else 1.0
    bass = np.clip(bass / max(0.25, bp95), 0.0, 1.0)
    for f_idx in range(1, total_frames):
        bass[f_idx] = max(bass[f_idx], bass[f_idx - 1] * 0.72)

    return duration, total_frames, bars, bass, trim_start_sec


def _sample_timeline(
    keyframes: list[dict],
    t: float,
    fallback_a: dict,
    fallback_b: dict,
    duration: float,
    transition_sec: Optional[float] = None,
) -> dict:
    """Sample/interpolate mix metadata & crossfader at timestamp t."""
    if not keyframes:
        has_b = bool((fallback_b.get("title") or "").strip())
        if has_b and duration > 4.0:
            mid = float(transition_sec) if (transition_sec is not None and transition_sec > 0.0) else (duration * 0.45)
            half = min(3.0, duration * 0.2)
            if t <= mid - half:
                cf = 0.0
            elif t >= mid + half:
                cf = 1.0
            else:
                cf = _smoothstep((t - (mid - half)) / max(0.1, 2.0 * half))
        else:
            cf = 0.0
        return {
            "crossfader": cf,
            "a_title": fallback_a.get("title") or "Deck A",
            "a_artist": fallback_a.get("artist") or "Soundpad Studio",
            "a_art": fallback_a.get("art") or "",
            "b_title": fallback_b.get("title") or "",
            "b_artist": fallback_b.get("artist") or "",
            "b_art": fallback_b.get("art") or "",
        }

    if t <= keyframes[0]["t"]:
        out = dict(keyframes[0])
        if not (out.get("b_title") or "").strip():
            out["crossfader"] = 0.0
        return out
    if t >= keyframes[-1]["t"]:
        out = dict(keyframes[-1])
        if not (out.get("b_title") or "").strip():
            out["crossfader"] = 0.0
        return out

    lo, hi = 0, len(keyframes) - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if keyframes[mid]["t"] <= t:
            lo = mid
        else:
            hi = mid
    k0 = keyframes[lo]
    k1 = keyframes[hi]
    dt = max(1e-4, float(k1["t"]) - float(k0["t"]))
    frac = max(0.0, min(1.0, (t - float(k0["t"])) / dt))
    cf0 = float(k0.get("crossfader", 0.0)) if (k0.get("b_title") or "").strip() else 0.0
    cf1 = float(k1.get("crossfader", 0.0)) if (k1.get("b_title") or "").strip() else 0.0
    cf = cf0 + (cf1 - cf0) * frac
    base = dict(k0 if frac < 0.5 else k1)
    if not (base.get("b_title") or "").strip():
        cf = 0.0
    base["crossfader"] = max(0.0, min(1.0, cf))
    return base


def _find_transition_markers(keyframes: list[dict], duration: float, has_b: bool) -> list[float]:
    if not keyframes:
        return [duration * 0.45] if (has_b and duration > 4.0) else []
    markers = []
    for i in range(1, len(keyframes)):
        c0 = float(keyframes[i - 1].get("crossfader", 0.0))
        c1 = float(keyframes[i].get("crossfader", 0.0))
        if (c0 < 0.5 <= c1) or (c0 > 0.5 >= c1):
            markers.append(float(keyframes[i]["t"]))
    return markers[:8]


def _paste_cover_coin_flip(
    canvas: Image.Image,
    cover_card: Image.Image,
    vinyl_disc: Image.Image,
    cx: float,
    cy: float,
    scale_y: float,
    x_squeeze: float,
    vinyl_angle: float,
    vinyl_offset_x: float,
    shade: float = 1.0,
):
    """Composite a spinning vinyl + 3D Y-axis coin-flipped cover card onto canvas."""
    x_squeeze = max(0.025, min(1.0, float(x_squeeze)))
    scale_y = max(0.05, float(scale_y))

    # 1. Vinyl peeking out from behind the sleeve (squeezes horizontally with the coin)
    if abs(vinyl_offset_x) > 1.0 and x_squeeze > 0.12:
        v_h = max(16, int(round(vinyl_disc.height * scale_y)))
        v_w = max(6, int(round(vinyl_disc.width * scale_y * x_squeeze)))
        v_rot = vinyl_disc.rotate(-vinyl_angle, resample=Image.Resampling.BILINEAR, expand=False)
        v_scaled = v_rot.resize((v_w, v_h), Image.Resampling.BILINEAR)
        if shade < 0.99:
            v_scaled = ImageEnhance.Brightness(v_scaled).enhance(shade)
        vx = int(round(cx + vinyl_offset_x * scale_y * x_squeeze - v_scaled.width / 2))
        vy = int(round(cy - v_scaled.height / 2))
        canvas.alpha_composite(v_scaled, (vx, vy))

    # 2. Cover sleeve card (3D coin flip squeeze on X-axis)
    c_h = max(16, int(round(cover_card.height * scale_y)))
    c_w = max(6, int(round(cover_card.width * scale_y * x_squeeze)))
    c_scaled = cover_card.resize((c_w, c_h), Image.Resampling.BILINEAR)
    if shade < 0.99:
        c_scaled = ImageEnhance.Brightness(c_scaled).enhance(shade)

    px = int(round(cx - c_scaled.width / 2))
    py = int(round(cy - c_scaled.height / 2))
    canvas.alpha_composite(c_scaled, (px, py))


def _draw_crossfader_rail(
    draw: ImageDraw.ImageDraw,
    x0: int,
    x1: int,
    y: int,
    cf: float,
    accent_a: Tuple[int, int, int],
    accent_b: Tuple[int, int, int],
    font_mono,
):
    """Draw a live animated DJ crossfader rail (A [──●──] B)."""
    cf = max(0.0, min(1.0, float(cf)))
    col_a = (*accent_a, 245) if cf < 0.65 else (148, 163, 184, 175)
    col_b = (*accent_b, 245) if cf > 0.35 else (148, 163, 184, 175)
    draw.text((x0, y - 9), "A", font=font_mono, fill=col_a)
    bw = draw.textlength("B", font=font_mono)
    draw.text((x1 - bw, y - 9), "B", font=font_mono, fill=col_b)

    tx0 = x0 + 28
    tx1 = x1 - 28
    if tx1 <= tx0 + 20:
        return
    draw.rounded_rectangle([tx0, y - 4, tx1, y + 4], radius=4, fill=(38, 43, 58, 255), outline=(255, 255, 255, 36), width=1)
    mid_x = int((tx0 + tx1) * 0.5)
    draw.line([(mid_x, y - 8), (mid_x, y + 8)], fill=(255, 255, 255, 75), width=2)

    knob_x = int(tx0 + (tx1 - tx0) * cf)
    active_col = _lerp_color(accent_a, accent_b, cf)
    if abs(knob_x - mid_x) > 3:
        lx0, lx1 = min(mid_x, knob_x), max(mid_x, knob_x)
        draw.rounded_rectangle([lx0, y - 3, lx1, y + 3], radius=3, fill=(*active_col, 220))

    draw.rounded_rectangle([knob_x - 9, y - 12, knob_x + 9, y + 12], radius=5, fill=(248, 250, 255, 255), outline=(*active_col, 255), width=2)
    draw.line([(knob_x, y - 7), (knob_x, y + 7)], fill=(18, 22, 34, 220), width=2)


def render_mix_video(
    audio_path: str,
    output_path: str,
    meta: Optional[dict] = None,
    aspect: str = "vertical",
    ffmpeg_bin: str = "ffmpeg",
    progress_cb: Optional[Callable[[float, str], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    transition_sec: Optional[float] = None,
    hook_text: str = "",
) -> str:
    """Render an animated DJ mix MP4 video from an audio recording and optional mix timeline."""
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    meta = meta or {}
    if not meta:
        sidecar = os.path.splitext(audio_path)[0] + ".mixmeta.json"
        if os.path.exists(sidecar):
            try:
                with open(sidecar, "r", encoding="utf-8") as f:
                    meta = json.load(f)
            except Exception:
                meta = {}

    aspect_norm = "landscape" if str(aspect).strip().lower() in ("landscape", "16:9", "wide", "youtube") else "vertical"
    width, height = (1280, 720) if aspect_norm == "landscape" else (720, 1280)
    fps = 30
    num_bars = 48

    if progress_cb:
        progress_cb(0.05, "Ses analiz ediliyor (FFT)...")

    duration, total_frames, bars, bass_arr, trim_start_sec = _analyze_audio(audio_path, ffmpeg_bin, fps=fps, num_bars=num_bars)

    raw_kfs = meta.get("keyframes") or []
    keyframes = []
    for kf in raw_kfs:
        nk = dict(kf)
        nk["t"] = max(0.0, float(kf.get("t", 0.0)) - trim_start_sec)
        keyframes.append(nk)
    if transition_sec is not None and transition_sec > 0.0:
        transition_sec = max(0.5, float(transition_sec) - trim_start_sec)
    fallback_a = meta.get("deck_a") or {}
    fallback_b = meta.get("deck_b") or {}

    # Resolve primary Deck A & Deck B titles/art across the mix
    first_kf = keyframes[0] if keyframes else {}
    last_kf = keyframes[-1] if keyframes else {}
    a_title = first_kf.get("a_title") or fallback_a.get("title") or os.path.splitext(os.path.basename(audio_path))[0]
    a_artist = first_kf.get("a_artist") or fallback_a.get("artist") or "Soundpad Studio"
    a_art_url = first_kf.get("a_art") or fallback_a.get("art") or ""

    b_title = ""
    b_artist = ""
    b_art_url = ""
    for kf in keyframes:
        if (kf.get("b_title") or "").strip():
            b_title = kf.get("b_title", "")
            b_artist = kf.get("b_artist", "")
            b_art_url = kf.get("b_art", "")
            if float(kf.get("crossfader", 0.0)) > 0.3:
                break
    if not b_title:
        b_title = last_kf.get("b_title") or fallback_b.get("title") or ""
        b_artist = last_kf.get("b_artist") or fallback_b.get("artist") or ""
        b_art_url = last_kf.get("b_art") or fallback_b.get("art") or ""

    has_b = bool(b_title.strip())
    if progress_cb:
        progress_cb(0.12, "Albüm kapakları hazırlanıyor...")

    accent_a_default = (34, 211, 138)
    accent_b_default = (244, 63, 94)
    img_a = _load_cover_image(a_art_url, accent_a_default, "A")
    img_b = _load_cover_image(b_art_url, accent_b_default, "B") if has_b else img_a

    accent_a = _extract_accent_color(img_a, accent_a_default)
    accent_b = _extract_accent_color(img_b, accent_b_default) if has_b else accent_a

    bg_a = _prepare_ambient_bg(img_a, width, height)
    bg_b = _prepare_ambient_bg(img_b, width, height) if has_b else bg_a

    card_size = 360 if aspect_norm == "landscape" else 430
    card_radius = 28 if aspect_norm == "landscape" else 32
    card_a = _prepare_cover_card(img_a, card_size, card_radius)
    card_b = _prepare_cover_card(img_b, card_size, card_radius) if has_b else card_a

    vinyl_a = _prepare_vinyl_disc(img_a, int(card_size * 0.88))
    vinyl_b = _prepare_vinyl_disc(img_b, int(card_size * 0.88)) if has_b else vinyl_a

    font_badge = _load_font(18 if aspect_norm == "landscape" else 20, bold=True)
    font_title = _load_font(42 if aspect_norm == "landscape" else 40, bold=True)
    font_artist = _load_font(26 if aspect_norm == "landscape" else 27, bold=False)
    font_sub = _load_font(17 if aspect_norm == "landscape" else 19, bold=True)
    font_mono = _load_font(17 if aspect_norm == "landscape" else 19, bold=True)

    logo_mini = _load_studio_logo(30 if aspect_norm == "landscape" else 32)
    logo_outro = _load_studio_logo(156 if aspect_norm == "landscape" else 184)
    outro_sec = 2.5
    outro_frames = int(round(outro_sec * fps))

    markers = _find_transition_markers(keyframes, duration, has_b)
    active_markers = markers if keyframes else ([float(transition_sec)] if transition_sec else markers)
    resolved_hook = (hook_text or str(meta.get("hook_text") or "")).strip()
    if not resolved_hook:
        resolved_hook = f"Wait for the {a_title} → {b_title} drop" if has_b else f"{a_title} — Live DJ Edit"

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    tmp_out = output_path + ".tmp.mp4"

    ff_cmd = [
        ffmpeg_bin, "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{width}x{height}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
    ]
    if trim_start_sec > 0.0:
        ff_cmd.extend(["-ss", f"{trim_start_sec:.3f}"])
    fade_out_st = max(0.0, duration - 1.2)
    ff_cmd.extend([
        "-i", audio_path,
        "-af", f"afade=t=out:st={fade_out_st:.2f}:d=1.2,apad=pad_dur={outro_sec:.2f}",
        "-t", f"{duration + outro_sec:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "320k",
        "-movflags", "+faststart",
        tmp_out,
    ])
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    center_x = width * 0.5
    cover_x = (width * 0.245) if aspect_norm == "landscape" else center_x
    cover_y = (height * 0.46) if aspect_norm == "landscape" else (height * 0.325)
    cf_display = 0.0
    cf_max_step = 1.0 / (2.8 * float(fps))

    last_main_rgb = None
    try:
        for f_idx in range(total_frames):
            if cancel_event is not None and cancel_event.is_set():
                proc.kill()
                raise RuntimeError("Video export cancelled")

            t = f_idx / float(fps)
            snap = _sample_timeline(keyframes, t, fallback_a, fallback_b, duration, transition_sec=transition_sec)
            cf_raw = float(snap.get("crossfader", 0.0)) if has_b else 0.0
            if f_idx == 0:
                cf_display = cf_raw
            else:
                diff = cf_raw - cf_display
                if abs(diff) <= cf_max_step:
                    cf_display = cf_raw
                else:
                    cf_display += cf_max_step if diff > 0 else -cf_max_step
            cf_eased = _smoothstep(cf_display)
            bass_val = float(bass_arr[f_idx])
            bar_vals = bars[f_idx]

            # 1. Crossfade ambient background
            if cf_eased <= 0.01 or not has_b:
                frame = bg_a.copy()
            elif cf_eased >= 0.99:
                frame = bg_b.copy()
            else:
                frame = Image.blend(bg_a, bg_b, cf_eased)

            canvas = frame.convert("RGBA")
            draw = ImageDraw.Draw(canvas, "RGBA")

            # 2. Top Studio Pill + Brand Logo Watermark
            is_mixing = has_b and (0.06 < cf_eased < 0.94)
            pill_text = "MIXING  A  →  B" if is_mixing else ("LIVE DJ MIX  •  OPEN SOURCE" if t < 2.2 else "SOUNDPAD STUDIO  •  DJ MIX")
            pill_color = (245, 158, 11) if is_mixing else _lerp_color(accent_a, accent_b, cf_eased)
            pw = int(draw.textlength(pill_text, font=font_badge)) + 64
            top_y = 32 if aspect_norm == "landscape" else 52
            px0 = 64 if aspect_norm == "landscape" else int(center_x - pw / 2)
            draw.rounded_rectangle([px0, top_y, px0 + pw, top_y + 38], radius=19, fill=(12, 14, 24, 210), outline=(*pill_color, 195), width=2)
            canvas.alpha_composite(logo_mini, (px0 + 6, top_y + (38 - logo_mini.height) // 2))
            draw.text((px0 + 44, top_y + 9), pill_text, font=font_badge, fill=(248, 250, 255, 255))

            if aspect_norm == "landscape":
                dl_txt = "github.com/byk1lla/soundpad-studio"
                dl_w = int(draw.textlength(dl_txt, font=font_mono)) + 26
                draw.rounded_rectangle([1216 - dl_w, top_y, 1216, top_y + 34], radius=17, fill=(12, 14, 24, 185), outline=(255, 255, 255, 45), width=1)
                draw.text((1216 - dl_w + 13, top_y + 7), dl_txt, font=font_mono, fill=(205, 215, 232, 225))

            # 2b. 3-Second Viral Hook Banner & Drop Countdown Badge
            next_drop_rem = min((m_sec - t for m_sec in active_markers if 0.0 < (m_sec - t) <= 3.0), default=None)
            if next_drop_rem is not None:
                cd_txt = f"DROP IN {next_drop_rem:.1f}s"
                cd_w = int(draw.textlength(cd_txt, font=font_badge)) + 34
                cd_x0 = 64 if aspect_norm == "landscape" else int(center_x - cd_w / 2)
                cd_y = top_y + 48
                pulse_a = int(195 + 55 * math.sin(t * 14.0))
                draw.rounded_rectangle([cd_x0, cd_y, cd_x0 + cd_w, cd_y + 34], radius=17, fill=(38, 22, 6, 232), outline=(245, 158, 11, pulse_a), width=2)
                draw.text((cd_x0 + 17, cd_y + 7), cd_txt, font=font_badge, fill=(254, 240, 138, 255))
            elif t < 3.8 and resolved_hook:
                hook_alpha = min(1.0, t / 0.35) if t < 0.35 else (max(0.0, (3.8 - t) / 0.55) if t > 3.25 else 1.0)
                if hook_alpha > 0.02:
                    max_hw = 480 if aspect_norm == "landscape" else (width - 96)
                    hk_txt = _truncate_text(draw, resolved_hook, font_sub, max_hw - 34)
                    hk_w = int(draw.textlength(hk_txt, font=font_sub)) + 34
                    hk_x0 = 64 if aspect_norm == "landscape" else int(center_x - hk_w / 2)
                    hk_y = top_y + 48 + int((1.0 - hook_alpha) * -6)
                    a_fill = int(round(215 * hook_alpha))
                    a_line = int(round(190 * hook_alpha))
                    a_txt = int(round(255 * hook_alpha))
                    draw.rounded_rectangle([hk_x0, hk_y, hk_x0 + hk_w, hk_y + 34], radius=17, fill=(14, 18, 30, a_fill), outline=(*accent_a, a_line), width=2)
                    draw.text((hk_x0 + 17, hk_y + 7), hk_txt, font=font_sub, fill=(248, 250, 255, a_txt))

            # 3. Animated Album Cover: Smooth 3D Coin-Flip (0° Deck A -> 90° -> 180° Deck B)
            pulse = 1.0 + bass_val * 0.04
            vinyl_deg = (t * 32.0) % 360.0
            vinyl_offset = card_size * 0.28

            theta = (cf_eased if has_b else 0.0) * math.pi
            cos_t = math.cos(theta)
            sin_t = math.sin(theta)
            x_squeeze = max(0.02, abs(cos_t))
            z_scale = pulse * (1.0 - 0.06 * sin_t)
            shade = 1.0 - 0.22 * sin_t

            if not has_b or cos_t >= 0.0:
                _paste_cover_coin_flip(
                    canvas, card_a, vinyl_a,
                    cover_x, cover_y,
                    z_scale, x_squeeze,
                    vinyl_deg, vinyl_offset,
                    shade=shade,
                )
            else:
                _paste_cover_coin_flip(
                    canvas, card_b, vinyl_b,
                    cover_x, cover_y,
                    z_scale, x_squeeze,
                    vinyl_deg + 45.0, vinyl_offset,
                    shade=shade,
                )

            cur_a_t = snap.get("a_title") or a_title
            cur_a_ar = snap.get("a_artist") or a_artist
            cur_b_t = snap.get("b_title") or b_title
            cur_b_ar = snap.get("b_artist") or b_artist
            if cf_eased < 0.5 or not has_b:
                show_t, show_ar = cur_a_t, cur_a_ar
                deck_lbl = "DECK A"
                deck_col = accent_a
            else:
                show_t, show_ar = cur_b_t, cur_b_ar
                deck_lbl = "DECK B"
                deck_col = accent_b
            accent_now = _lerp_color(accent_a, accent_b, cf_eased)

            if aspect_norm == "landscape":
                # --- LANDSCAPE (16:9): Right-Side Glass Studio Card + Full-Width Timeline ---
                panel_x0, panel_y0 = 600, 72
                panel_x1, panel_y1 = 1216, 588
                draw.rounded_rectangle(
                    [panel_x0, panel_y0, panel_x1, panel_y1],
                    radius=28,
                    fill=(10, 12, 22, 165),
                    outline=(255, 255, 255, 34),
                    width=1,
                )
                pad_in = 36
                tx = panel_x0 + pad_in
                max_tw = (panel_x1 - panel_x0) - pad_in * 2

                # Deck Pill (left-aligned)
                dlw = int(draw.textlength(deck_lbl, font=font_sub)) + 26
                draw.rounded_rectangle([tx, panel_y0 + 30, tx + dlw, panel_y0 + 58], radius=14, fill=(*deck_col, 55), outline=(*deck_col, 220), width=2)
                draw.text((tx + 13, panel_y0 + 34), deck_lbl, font=font_sub, fill=(248, 250, 255, 255))

                # 2-line wrapped Title & Artist
                t_lines = _wrap_text(draw, show_t, font_title, max_tw, max_lines=2)
                ty = panel_y0 + 78
                for li, line_txt in enumerate(t_lines):
                    draw.text((tx, ty + li * 48), line_txt, font=font_title, fill=(255, 255, 255, 255))
                ar_y = ty + len(t_lines) * 48 + 8
                ar_str = _truncate_text(draw, show_ar, font_artist, max_tw)
                draw.text((tx, ar_y), ar_str, font=font_artist, fill=(196, 206, 224, 232))

                if is_mixing:
                    next_txt = _truncate_text(draw, f"MIXING:  {cur_a_t}  →  {cur_b_t}", font_sub, max_tw)
                    draw.text((tx, ar_y + 42), next_txt, font=font_sub, fill=(245, 180, 70, 245))

                # Live Animated Crossfader Rail
                if has_b:
                    _draw_crossfader_rail(draw, tx, tx + max_tw, panel_y1 - 182, cf_eased, accent_a, accent_b, font_mono)

                # 48-Band Spectrum inside bottom of right card (zero overlap!)
                spec_x0 = tx
                spec_w = max_tw
                spec_base_y = panel_y1 - 44
                max_bar_h = 104
                step = spec_w / float(num_bars)
                bar_w = max(4, int(step * 0.62))
                for i in range(num_bars):
                    amp = float(bar_vals[i])
                    bh = max(4, int(amp * max_bar_h))
                    bx0 = int(spec_x0 + i * step)
                    pos_t = i / float(max(1, num_bars - 1))
                    col = _lerp_color(accent_now, (255, 255, 255), 0.16 + 0.28 * amp * pos_t)
                    draw.rounded_rectangle([bx0, spec_base_y - bh, bx0 + bar_w, spec_base_y], radius=max(2, bar_w // 2), fill=(*col, 238))
                    ref_h = max(2, int(bh * 0.20))
                    draw.rounded_rectangle([bx0, spec_base_y + 4, bx0 + bar_w, spec_base_y + 4 + ref_h], radius=max(2, bar_w // 2), fill=(*col, 46))

                # Full-width Bottom Progress Bar
                bar_x0, bar_x1, bar_y = 64, 1216, 646
            else:
                # --- VERTICAL (9:16): Clean Centered Reels/Shorts Card (115px TikTok/Reels bottom safe-zone) ---
                panel_x0, panel_y0 = 42, 665
                panel_x1, panel_y1 = width - 42, height - 115
                draw.rounded_rectangle(
                    [panel_x0, panel_y0, panel_x1, panel_y1],
                    radius=30,
                    fill=(10, 12, 22, 165),
                    outline=(255, 255, 255, 34),
                    width=1,
                )
                max_tw = (panel_x1 - panel_x0) - 56

                # Deck Pill (centered)
                dlw = int(draw.textlength(deck_lbl, font=font_sub)) + 26
                dlx0 = int(center_x - dlw / 2)
                draw.rounded_rectangle([dlx0, panel_y0 + 22, dlx0 + dlw, panel_y0 + 50], radius=14, fill=(*deck_col, 55), outline=(*deck_col, 220), width=2)
                draw.text((dlx0 + 13, panel_y0 + 26), deck_lbl, font=font_sub, fill=(248, 250, 255, 255))

                # 2-line wrapped Title & Artist
                t_lines = _wrap_text(draw, show_t, font_title, max_tw, max_lines=2)
                ty = panel_y0 + 66
                for li, line_txt in enumerate(t_lines):
                    lw = draw.textlength(line_txt, font=font_title)
                    draw.text((center_x - lw / 2, ty + li * 44), line_txt, font=font_title, fill=(255, 255, 255, 255))
                ar_y = ty + len(t_lines) * 44 + 6
                ar_str = _truncate_text(draw, show_ar, font_artist, max_tw)
                aw = draw.textlength(ar_str, font=font_artist)
                draw.text((center_x - aw / 2, ar_y), ar_str, font=font_artist, fill=(196, 206, 224, 232))

                if is_mixing:
                    next_txt = _truncate_text(draw, f"{cur_a_t}  →  {cur_b_t}", font_sub, max_tw)
                    nw = draw.textlength(next_txt, font=font_sub)
                    draw.text((center_x - nw / 2, ar_y + 36), next_txt, font=font_sub, fill=(245, 180, 70, 245))

                # Live Animated Crossfader Rail
                spec_w = max_tw
                spec_x0 = int(center_x - spec_w / 2)
                if has_b:
                    _draw_crossfader_rail(draw, spec_x0, spec_x0 + spec_w, panel_y1 - 242, cf_eased, accent_a, accent_b, font_mono)

                # 48-Band Spectrum above bottom progress bar
                spec_base_y = panel_y1 - 92
                max_bar_h = 115
                step = spec_w / float(num_bars)
                bar_w = max(4, int(step * 0.62))
                for i in range(num_bars):
                    amp = float(bar_vals[i])
                    bh = max(4, int(amp * max_bar_h))
                    bx0 = int(spec_x0 + i * step)
                    pos_t = i / float(max(1, num_bars - 1))
                    col = _lerp_color(accent_now, (255, 255, 255), 0.16 + 0.28 * amp * pos_t)
                    draw.rounded_rectangle([bx0, spec_base_y - bh, bx0 + bar_w, spec_base_y], radius=max(2, bar_w // 2), fill=(*col, 238))
                    ref_h = max(2, int(bh * 0.20))
                    draw.rounded_rectangle([bx0, spec_base_y + 4, bx0 + bar_w, spec_base_y + 4 + ref_h], radius=max(2, bar_w // 2), fill=(*col, 46))

                bar_x0, bar_x1, bar_y = spec_x0, spec_x0 + spec_w, panel_y1 - 46

            # Shared Bottom Progress Bar + Transition Markers
            prog = max(0.0, min(1.0, t / max(0.1, duration)))
            fill_x = int(bar_x0 + (bar_x1 - bar_x0) * prog)
            draw.rounded_rectangle([bar_x0, bar_y, bar_x1, bar_y + 5], radius=3, fill=(52, 58, 76, 255))
            if fill_x > bar_x0 + 2:
                draw.rounded_rectangle([bar_x0, bar_y, fill_x, bar_y + 5], radius=3, fill=(*accent_now, 245))
            for m_sec in active_markers:
                mx = int(bar_x0 + (bar_x1 - bar_x0) * max(0.0, min(1.0, m_sec / max(0.1, duration))))
                draw.ellipse([mx - 4, bar_y - 2, mx + 4, bar_y + 7], fill=(245, 158, 11, 255))
            draw.ellipse([fill_x - 6, bar_y - 3, fill_x + 6, bar_y + 9], fill=(255, 255, 255, 255))

            t_left = _fmt_time(t)
            t_right = _fmt_time(duration)
            draw.text((bar_x0, bar_y + 12), t_left, font=font_mono, fill=(205, 214, 230, 215))
            rw = draw.textlength(t_right, font=font_mono)
            draw.text((bar_x1 - rw, bar_y + 12), t_right, font=font_mono, fill=(205, 214, 230, 215))

            main_rgb = canvas.convert("RGB")
            last_main_rgb = main_rgb
            proc.stdin.write(main_rgb.tobytes())

            if progress_cb and (f_idx % 15 == 0 or f_idx == total_frames - 1):
                pct = 0.15 + 0.72 * ((f_idx + 1) / float(total_frames))
                progress_cb(pct, f"Video işleniyor ({int(pct * 100)}%)...")

        # 7. Branded Outro CTA Card with Smooth Cross-Dissolve, Logo Zoom-In & Slide-Up
        outro_bg = bg_b.copy() if has_b else bg_a.copy()
        cy_logo = int(height * (0.34 if aspect_norm == "landscape" else 0.33))
        h1 = "MIXED WITH SOUNDPAD STUDIO"
        pill_os = "FREE & OPEN SOURCE  •  GPL-3.0"
        url_txt = "github.com/byk1lla/soundpad-studio"
        plat_txt = "macOS  •  Windows  •  Linux"

        for oi in range(outro_frames):
            if cancel_event is not None and cancel_event.is_set():
                proc.kill()
                raise RuntimeError("Video export cancelled")

            # Smooth 0.67s (20 frames) entrance easing
            p_in = min(1.0, (oi + 1) / 20.0)
            ease = _smoothstep(p_in)
            # Subtle spring overshoot on logo scale (0.68 -> 1.04 -> 1.0)
            if p_in < 0.75:
                l_scale = 0.68 + 0.36 * _smoothstep(p_in / 0.75)
            else:
                l_scale = 1.04 - 0.04 * _smoothstep((p_in - 0.75) / 0.25)

            if last_main_rgb is not None and ease < 0.99:
                base_frame = Image.blend(last_main_rgb, outro_bg, ease)
            else:
                base_frame = outro_bg.copy()

            ocanvas = base_frame.convert("RGBA")
            odraw = ImageDraw.Draw(ocanvas)

            # Scaled & faded Logo
            lsz = max(24, int(round(logo_outro.width * l_scale)))
            l_img = logo_outro.resize((lsz, lsz), Image.Resampling.BILINEAR)
            if ease < 0.99:
                la = l_img.getchannel("A").point(lambda px: int(px * ease))
                l_img.putalpha(la)
            ocanvas.alpha_composite(l_img, (int(center_x - lsz / 2), cy_logo - lsz // 2))

            # Slide-up text & CTA pill
            slide_y = int(round((1.0 - ease) * 34.0))
            txt_a = int(round(255 * ease))
            h1_w = odraw.textlength(h1, font=font_title)
            odraw.text((center_x - h1_w / 2, cy_logo + logo_outro.height // 2 + 28 + slide_y), h1, font=font_title, fill=(255, 255, 255, txt_a))

            pos_w = int(odraw.textlength(pill_os, font=font_badge)) + 36
            pos_y = cy_logo + logo_outro.height // 2 + 88 + slide_y
            pulse_glow = 0.5 + 0.5 * math.sin(oi * 0.22)
            pill_fill_a = int(round((40 + 25 * pulse_glow) * ease))
            odraw.rounded_rectangle(
                [int(center_x - pos_w / 2), pos_y, int(center_x + pos_w / 2), pos_y + 38],
                radius=19,
                fill=(34, 211, 138, pill_fill_a),
                outline=(34, 211, 138, int(round(220 * ease))),
                width=2,
            )
            odraw.text((center_x - odraw.textlength(pill_os, font=font_badge) / 2, pos_y + 8), pill_os, font=font_badge, fill=(240, 253, 244, txt_a))

            uw = odraw.textlength(url_txt, font=font_artist)
            odraw.text((center_x - uw / 2, pos_y + 58), url_txt, font=font_artist, fill=(34, 211, 238, txt_a))

            plw = odraw.textlength(plat_txt, font=font_sub)
            odraw.text((center_x - plw / 2, pos_y + 102), plat_txt, font=font_sub, fill=(196, 206, 224, int(round(225 * ease))))

            proc.stdin.write(ocanvas.convert("RGB").tobytes())
        if progress_cb:
            progress_cb(0.95, "Outro & MP4 paketleniyor...")

        proc.stdin.close()
        stderr_bytes = proc.stderr.read() if proc.stderr else b""
        ret = proc.wait(timeout=60)
        if ret != 0 or not os.path.exists(tmp_out):
            raise RuntimeError(f"FFmpeg encode failed ({ret}): {stderr_bytes.decode('utf-8', errors='replace')[:220]}")

        os.replace(tmp_out, output_path)
        caption_path = os.path.splitext(output_path)[0] + ".caption.txt"
        try:
            mix_headline = f"{a_title} → {b_title}" if has_b else a_title
            artist_line = f"{a_artist} × {b_artist}" if (has_b and b_artist and b_artist != a_artist) else a_artist
            caption_body = (
                f"{resolved_hook}\n\n"
                f"Tracklist: {mix_headline}\n"
                f"Artists: {artist_line}\n\n"
                f"Mixed live in Soundpad Studio (Free & Open Source):\n"
                f"https://github.com/byk1lla/soundpad-studio\n\n"
                f"#djmix #mashup #soundpadstudio #transitions #shorts #reels #tiktok #musicproducer\n"
            )
            with open(caption_path, "w", encoding="utf-8") as cf_out:
                cf_out.write(caption_body)
        except Exception:
            pass
        if progress_cb:
            progress_cb(1.0, f"Video hazır: {os.path.basename(output_path)}")
        return output_path
    except Exception:
        try:
            if proc.poll() is None:
                proc.kill()
        except Exception:
            pass
        if os.path.exists(tmp_out):
            try:
                os.remove(tmp_out)
            except OSError:
                pass
        raise
