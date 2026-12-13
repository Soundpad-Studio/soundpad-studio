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
    """Create a full-bleed Picture-Disc vinyl record with album art fitted inside the round disc."""
    disc = Image.new("RGBA", (disc_size, disc_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(disc, "RGBA")
    cx = cy = disc_size // 2
    r_outer = disc_size // 2 - 4

    # Outer dark vinyl rim
    draw.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], fill=(14, 15, 19, 255), outline=(255, 255, 255, 48), width=2)

    # Full circular album art inside the vinyl disc
    r_art = int(r_outer * 0.93)
    art_sz = r_art * 2
    art_sq = cover_img.resize((art_sz, art_sz), Image.Resampling.LANCZOS).convert("RGBA")
    amask = Image.new("L", (art_sz, art_sz), 0)
    ImageDraw.Draw(amask).ellipse([0, 0, art_sz - 1, art_sz - 1], fill=255)
    disc.paste(art_sq, (cx - r_art, cy - r_art), amask)

    # Concentric vinyl grooves + subtle glossy sheen over the picture disc
    groove_layer = Image.new("RGBA", (disc_size, disc_size), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(groove_layer, "RGBA")
    for frac in (0.92, 0.85, 0.78, 0.71, 0.64, 0.57, 0.50, 0.43, 0.36):
        rg = int(r_outer * frac)
        gdraw.ellipse([cx - rg, cy - rg, cx + rg, cy + rg], outline=(10, 12, 16, 48), width=2)
        gdraw.ellipse([cx - rg + 1, cy - rg + 1, cx + rg - 1, cy + rg - 1], outline=(255, 255, 255, 20), width=1)
    # Center collar ring + spindle hole
    r_collar = int(r_outer * 0.13)
    gdraw.ellipse([cx - r_collar, cy - r_collar, cx + r_collar, cy + r_collar], fill=(20, 22, 28, 235), outline=(255, 255, 255, 110), width=2)
    r_hole = max(9, int(r_outer * 0.045))
    gdraw.ellipse([cx - r_hole, cy - r_hole, cx + r_hole, cy + r_hole], fill=(10, 11, 14, 255), outline=(255, 255, 255, 140), width=2)
    disc = Image.alpha_composite(disc, groove_layer)
    return disc


def _prepare_ambient_bg(cover_img: Image.Image, width: int, height: int) -> Image.Image:
    """Create a matte anodized Teenage-Engineering/MPC hardware chassis with subtle album glow."""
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

    small = cropped.resize((max(120, width // 6), max(120, height // 6)), Image.Resampling.BILINEAR)
    blurred = small.filter(ImageFilter.GaussianBlur(radius=28))
    blurred = ImageEnhance.Brightness(blurred).enhance(0.22)
    blurred = ImageEnhance.Color(blurred).enhance(1.15)
    glow = blurred.resize((width, height), Image.Resampling.BILINEAR).convert("RGBA")

    # Matte anodized gunmetal chassis base (#131418) blended with subtle album mood
    chassis = Image.new("RGBA", (width, height), (19, 20, 24, 210))
    bg = Image.alpha_composite(glow, chassis)
    draw = ImageDraw.Draw(bg, "RGBA")

    # Subtle machined dot-matrix texture
    step = 24
    for y in range(16, height, step):
        for x in range(16, width, step):
            draw.point((x, y), fill=(255, 255, 255, 11))

    # 4 corner machined hex-screw details
    for sx, sy in ((22, 22), (width - 22, 22), (22, height - 22), (width - 22, height - 22)):
        draw.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=(28, 30, 36, 255), outline=(255, 255, 255, 28), width=1)
        draw.line([(sx - 3, sy - 2), (sx + 3, sy + 2)], fill=(10, 11, 14, 220), width=1)

    return bg.convert("RGB")


_PERSP_CACHE: dict[tuple[int, float, float], tuple[float, ...]] = {}


def _get_perspective_coeffs(size: int, tilt_y: float = 0.72, top_shrink: float = 0.085) -> tuple[float, ...]:
    """Compute & cache PIL PERSPECTIVE coefficients mapping a square to a 3D tilted plane."""
    key = (size, tilt_y, top_shrink)
    if key in _PERSP_CACHE:
        return _PERSP_CACHE[key]
    w = float(size)
    y_top = w * (1.0 - tilt_y) * 0.5
    y_bot = w * (1.0 + tilt_y) * 0.5
    # Output (tilted) -> Input (square) mapping for PIL.Image.Transform.PERSPECTIVE
    out_pts = [
        (w * top_shrink, y_top),
        (w * (1.0 - top_shrink), y_top),
        (w, y_bot),
        (0.0, y_bot),
    ]
    in_pts = [(0.0, 0.0), (w, 0.0), (w, w), (0.0, w)]
    matrix = []
    rhs = []
    for (ox, oy), (ix, iy) in zip(out_pts, in_pts):
        matrix.append([ox, oy, 1.0, 0.0, 0.0, 0.0, -ix * ox, -ix * oy])
        matrix.append([0.0, 0.0, 0.0, ox, oy, 1.0, -iy * ox, -iy * oy])
        rhs.extend([ix, iy])
    coeffs = tuple(float(v) for v in np.linalg.solve(np.array(matrix, dtype=np.float64), np.array(rhs, dtype=np.float64)))
    _PERSP_CACHE[key] = coeffs
    return coeffs


def _tilt_perspective_rgba(img_sq: Image.Image, tilt_y: float = 0.72, top_shrink: float = 0.085) -> Image.Image:
    """Warp a square RGBA image into a 3D-angled perspective plane."""
    sz = img_sq.width
    coeffs = _get_perspective_coeffs(sz, tilt_y=tilt_y, top_shrink=top_shrink)
    return img_sq.transform((sz, sz), Image.Transform.PERSPECTIVE, coeffs, resample=Image.Resampling.BILINEAR)


def _draw_platter_base(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    card_size: int,
    t: float,
    accent: tuple[int, int, int],
):
    """Draw a 3D-angled DJ turntable plinth, thick machined platter bevel, and stroboscopic dots."""
    rx = int(card_size * 0.63)
    tilt_y = 0.72
    ry = int(rx * tilt_y)

    # 1. 3D Angled Turntable Plinth (machined deck body underneath the platter)
    pw_top = int(rx * 1.18)
    pw_bot = int(rx * 1.30)
    py_top = int(cy - ry * 1.16)
    py_bot = int(cy + ry * 1.18)
    # Front 3D thickness edge of plinth
    draw.polygon(
        [(cx - pw_bot, py_bot), (cx + pw_bot, py_bot), (cx + pw_bot, py_bot + 14), (cx - pw_bot, py_bot + 14)],
        fill=(14, 15, 19, 255),
        outline=(55, 60, 72, 160),
    )
    # Top deck surface of plinth
    draw.polygon(
        [(cx - pw_top, py_top), (cx + pw_top, py_top), (cx + pw_bot, py_bot), (cx - pw_bot, py_bot)],
        fill=(24, 26, 32, 248),
        outline=(68, 74, 88, 190),
    )
    # Recessed Start/Stop hardware button on bottom-left of plinth
    bx, by = int(cx - pw_bot + 26), int(py_bot - 30)
    draw.rectangle([bx, by, bx + 28, by + 16], fill=(16, 17, 22, 255), outline=(95, 102, 118, 220), width=1)
    draw.rectangle([bx + 5, by + 5, bx + 11, by + 11], fill=(*accent, 235))

    # 2. 3D Platter Sidewall Thickness (stacked bevel below ellipse)
    for dz in range(11, 0, -2):
        shade = 26 + (11 - dz) * 2
        draw.ellipse(
            [cx - rx, cy - ry + dz, cx + rx, cy + ry + dz],
            fill=(shade, shade + 2, shade + 6, 255),
            outline=(70, 75, 88, 180) if dz == 11 else None,
        )

    # 3. Platter Top Face + Recessed Well
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(20, 22, 28, 255), outline=(92, 98, 112, 220), width=2)
    draw.ellipse([cx - rx + 12, cy - ry + 9, cx + rx - 12, cy + ry - 9], fill=(12, 13, 17, 255), outline=(48, 52, 62, 180), width=1)

    # 4. Rotating Stroboscopic Dots around 3D tilted rim
    n_dots = 36
    base_ang = t * 0.55
    for i in range(n_dots):
        ang = base_ang + (2.0 * math.pi * i) / n_dots
        dx = cx + (rx - 6) * math.cos(ang)
        dy = cy + (ry - 5) * math.sin(ang)
        col = (*accent, 175) if (i % 3 == 0) else (175, 182, 198, 85)
        draw.ellipse([dx - 2, dy - 1.5, dx + 2, dy + 1.5], fill=col)

    # 5. 3D Raised Chrome Spindle Pin
    draw.line([(cx, cy + 2), (cx, cy - 8)], fill=(215, 222, 235, 255), width=4)
    draw.ellipse([cx - 3, cy - 10, cx + 3, cy - 6], fill=(255, 255, 255, 255))


def _paste_vinyl_record(
    canvas: Image.Image,
    vinyl_disc: Image.Image,
    cx: float,
    cy: float,
    angle: float,
    scale: float = 1.0,
    alpha: float = 1.0,
):
    """Rotate, 3D-tilt, scale, and composite a Picture-Disc vinyl record onto the platter."""
    alpha = max(0.0, min(1.0, float(alpha)))
    if alpha <= 0.02:
        return
    rot = vinyl_disc.rotate(-angle, resample=Image.Resampling.BILINEAR, expand=False)
    tilted = _tilt_perspective_rgba(rot, tilt_y=0.72, top_shrink=0.085)
    if abs(scale - 1.0) > 0.005:
        nw = max(24, int(round(tilted.width * scale)))
        nh = max(24, int(round(tilted.height * scale)))
        tilted = tilted.resize((nw, nh), Image.Resampling.BILINEAR)
    if alpha < 0.99:
        ra = tilted.getchannel("A").point(lambda px: int(px * alpha))
        tilted.putalpha(ra)
    px = int(round(cx - tilted.width / 2))
    py = int(round(cy - tilted.height / 2))
    canvas.alpha_composite(tilted, (px, py))


def _draw_tonearm(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    card_size: int,
    t: float,
    arm_park: float = 0.0,
):
    """Draw an authentic Technics-style 3D S-shaped tonearm, gimbal, counterweight, and angled headshell."""
    rx = int(card_size * 0.63)
    ry = int(rx * 0.72)

    # Gimbal pivot mounted on upper-right of 3D plinth
    piv_x = cx + rx * 0.95
    piv_y = cy - ry * 0.58

    # Play tip on vinyl groove vs parked rest clip on plinth edge
    play_x = cx + rx * 0.50
    play_y = cy + ry * 0.36 + math.sin(t * 2.0) * 1.2
    park_x = cx + rx * 1.10
    park_y = cy + ry * 0.42
    tip_x = play_x + (park_x - play_x) * arm_park
    tip_y = play_y + (park_y - play_y) * arm_park

    # Tonearm rest clip on plinth
    draw.rectangle([park_x - 5, park_y - 4, park_x + 7, park_y + 6], fill=(34, 38, 46, 255), outline=(120, 126, 140, 220), width=1)

    # Unit vector from pivot to tip & perpendicular normal
    vx, vy = tip_x - piv_x, tip_y - piv_y
    arm_len = max(1.0, math.hypot(vx, vy))
    ux, uy = vx / arm_len, vy / arm_len
    nx, ny = -uy, ux

    # 1. Counterweight behind pivot
    cw0_x, cw0_y = piv_x - ux * 16.0, piv_y - uy * 16.0
    cw1_x, cw1_y = piv_x - ux * 42.0, piv_y - uy * 42.0
    draw.line([(cw0_x + 3, cw0_y + 5), (cw1_x + 3, cw1_y + 5)], fill=(0, 0, 0, 135), width=14)
    draw.line([(cw0_x, cw0_y), (cw1_x, cw1_y)], fill=(72, 76, 88, 255), width=13)
    draw.line([(cw0_x - ux * 6, cw0_y - uy * 6), (cw0_x - ux * 20, cw0_y - uy * 20)], fill=(175, 182, 196, 255), width=13)
    draw.line([(cw0_x - ux * 2, cw0_y - uy * 2), (cw1_x, cw1_y)], fill=(235, 240, 248, 160), width=2)

    # 2. 3D Gimbal Housing Assembly
    draw.ellipse([piv_x - 24, piv_y - 18, piv_x + 24, piv_y + 18], fill=(18, 20, 26, 255), outline=(88, 94, 108, 230), width=2)
    draw.ellipse([piv_x - 16, piv_y - 12, piv_x + 16, piv_y + 12], fill=(42, 46, 56, 255), outline=(150, 158, 174, 220), width=1)
    draw.rectangle([piv_x - 8, piv_y - 14, piv_x + 8, piv_y + 10], fill=(64, 70, 82, 255), outline=(200, 208, 222, 210), width=1)
    draw.ellipse([piv_x - 4, piv_y - 6, piv_x + 4, piv_y + 2], fill=(255, 107, 43, 255))

    # 3. Smooth S-Shaped Brushed Chrome Tonearm Tube
    pts = []
    shadow_pts = []
    steps = 18
    lift_z = 4.0 + 7.0 * arm_park
    for i in range(steps + 1):
        s = i / float(steps)
        # S-curve: swing gently right (+normal) then inward (-normal) toward headshell
        s_off = math.sin(s * math.pi * 1.85) * 14.0 * (1.0 - 0.35 * s)
        px = piv_x + vx * s + nx * s_off
        py = piv_y + vy * s + ny * s_off - math.sin(s * math.pi) * 3.0
        pts.append((px, py))
        shadow_pts.append((px + 4, py + lift_z + 5))

    draw.line(shadow_pts, fill=(0, 0, 0, 125), width=6, joint="curve")
    draw.line(pts, fill=(148, 156, 170, 255), width=6, joint="curve")
    draw.line([(x, y - 1) for (x, y) in pts], fill=(242, 246, 255, 220), width=2, joint="curve")

    # 4. Angled DJ Headshell + Cartridge + Finger Lift
    hx, hy = pts[-1]
    # Angle headshell inward toward the spindle
    ang_h = math.atan2(vy, vx) + 0.38
    hux, huy = math.cos(ang_h), math.sin(ang_h)
    hnx, hny = -huy, hux
    c0x, c0y = hx, hy
    c1x, c1y = hx + hux * 22.0, hy + huy * 22.0
    draw.line([(c0x + 3, c0y + lift_z + 4), (c1x + 3, c1y + lift_z + 4)], fill=(0, 0, 0, 130), width=10)
    draw.line([(c0x, c0y), (c1x, c1y)], fill=(28, 30, 36, 255), width=10)
    draw.line([(c0x + hux * 3, c0y + huy * 3), (c1x - hux * 2, c1y - huy * 2)], fill=(75, 82, 96, 255), width=6)
    # Finger lift wire on outer side
    fl_x, fl_y = hx + hux * 10.0 - hnx * 9.0, hy + huy * 10.0 - hny * 9.0
    draw.line([(hx + hux * 10.0, hy + huy * 10.0), (fl_x, fl_y)], fill=(220, 226, 238, 240), width=2)
    # Glowing stylus needle indicator
    draw.ellipse([c1x - 3, c1y - 3, c1x + 3, c1y + 3], fill=(255, 107, 43, 255))


def _draw_led_spectrum(
    draw: ImageDraw.ImageDraw,
    x0: int,
    base_y: int,
    spec_w: int,
    max_bar_h: int,
    bar_vals,
    accent_now: tuple[int, int, int],
):
    """Draw a 32-column segmented hardware LED VU spectrum (MPC / DJM style)."""
    cols = 32
    vals = np.interp(np.linspace(0.0, 1.0, cols), np.linspace(0.0, 1.0, len(bar_vals)), bar_vals)
    step = spec_w / float(cols)
    bar_w = max(6, int(step * 0.68))
    seg_h = 6
    seg_gap = 3
    seg_pitch = seg_h + seg_gap
    max_segs = max(4, max_bar_h // seg_pitch)

    for i in range(cols):
        amp = float(vals[i])
        lit_segs = max(1, int(round(amp * max_segs)))
        bx0 = int(x0 + i * step)
        for s in range(max_segs):
            sy1 = base_y - s * seg_pitch
            sy0 = sy1 - seg_h
            if s < lit_segs:
                frac = s / float(max(1, max_segs - 1))
                if frac >= 0.85:
                    col = (239, 68, 68, 245)
                elif frac >= 0.65:
                    col = (245, 158, 11, 240)
                else:
                    col = (*_lerp_color(accent_now, (255, 255, 255), 0.14 * frac), 240)
            else:
                col = (30, 32, 40, 210)
            draw.rectangle([bx0, sy0, bx0 + bar_w, sy1], fill=col)


def _remap_time_after_cuts(t_orig: float, trim_start_sec: float, removed_gaps: list[tuple[float, float]]) -> float:
    """Map an original audio timestamp to the gap-trimmed video timeline."""
    t_val = float(t_orig) - float(trim_start_sec)
    for c_start, c_end in removed_gaps:
        if t_orig > c_start:
            t_val -= min(t_orig, c_end) - c_start
    return max(0.0, t_val)


def _analyze_audio(audio_path: str, ffmpeg_bin: str, fps: int = 30, num_bars: int = 48):
    """Decode audio to mono 22050 Hz PCM, trim dead-air gaps, and compute FFT spectrum + bass envelope."""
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

    # Detect and remove long mid-mix dead-air gaps (>= 2.0s) so video has continuous music
    total_post_sec = len(samples) / float(sr)
    hop = int(sr * 0.1)
    n_chunks = len(samples) // hop
    removed_gaps: list[tuple[float, float]] = []
    kept_segments: list[tuple[float, float]] = []
    if n_chunks > 25:
        is_silent = [
            float(np.sqrt(np.mean(samples[i * hop:(i + 1) * hop] ** 2))) < 0.004
            for i in range(n_chunks)
        ]
        ci = 0
        while ci < n_chunks:
            if is_silent[ci]:
                cj = ci
                while cj < n_chunks and is_silent[cj]:
                    cj += 1
                gap_dur = (cj - ci) * 0.1
                if gap_dur >= 2.0 and cj < n_chunks - 2 and ci > 2:
                    c_start = round(trim_start_sec + ci * 0.1 + 0.15, 3)
                    c_end = round(trim_start_sec + cj * 0.1 - 0.10, 3)
                    if c_end - c_start >= 1.5:
                        removed_gaps.append((c_start, c_end))
                ci = cj
            else:
                ci += 1

    if removed_gaps:
        parts = []
        cursor = trim_start_sec
        for c_start, c_end in removed_gaps:
            if c_start > cursor + 0.05:
                kept_segments.append((cursor, c_start))
                s_i = max(0, int(round((cursor - trim_start_sec) * sr)))
                e_i = min(len(samples), int(round((c_start - trim_start_sec) * sr)))
                parts.append(samples[s_i:e_i])
            cursor = c_end
        end_orig = trim_start_sec + total_post_sec
        if end_orig > cursor + 0.05:
            kept_segments.append((cursor, end_orig))
            s_i = max(0, int(round((cursor - trim_start_sec) * sr)))
            parts.append(samples[s_i:])
        if parts:
            samples = np.concatenate(parts)
    else:
        kept_segments = [(trim_start_sec, trim_start_sec + total_post_sec)]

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

    return duration, total_frames, bars, bass, trim_start_sec, kept_segments, removed_gaps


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
    """Draw a machined DJ hardware crossfader slot with calibrated ticks and aluminum cap."""
    cf = max(0.0, min(1.0, float(cf)))
    col_a = (*accent_a, 245) if cf < 0.65 else (120, 128, 145, 190)
    col_b = (*accent_b, 245) if cf > 0.35 else (120, 128, 145, 190)
    draw.text((x0, y - 9), "A", font=font_mono, fill=col_a)
    bw = draw.textlength("B", font=font_mono)
    draw.text((x1 - bw, y - 9), "B", font=font_mono, fill=col_b)

    tx0 = x0 + 28
    tx1 = x1 - 28
    if tx1 <= tx0 + 20:
        return

    # Calibrated faceplate tick marks
    for ti in range(9):
        kx = int(tx0 + (tx1 - tx0) * (ti / 8.0))
        th = 11 if ti == 4 else (8 if ti in (0, 8) else 6)
        tcol = (255, 255, 255, 110) if ti == 4 else (255, 255, 255, 42)
        draw.line([(kx, y - th), (kx, y + th)], fill=tcol, width=1)

    # Recessed dark fader channel
    draw.rectangle([tx0, y - 3, tx1, y + 3], fill=(8, 9, 12, 255), outline=(58, 62, 74, 220), width=1)
    knob_x = int(tx0 + (tx1 - tx0) * cf)
    active_col = _lerp_color(accent_a, accent_b, cf)

    # Machined aluminum fader cap with Teenage Engineering orange center hairline
    draw.rectangle([knob_x - 11, y - 14, knob_x + 11, y + 14], fill=(42, 45, 54, 255), outline=(145, 152, 168, 220), width=1)
    draw.rectangle([knob_x - 9, y - 12, knob_x + 9, y + 12], fill=(228, 232, 240, 255))
    draw.line([(knob_x, y - 11), (knob_x, y + 11)], fill=(255, 107, 43, 255), width=2)
    draw.point((knob_x - 6, y - 9), fill=(*active_col, 255))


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

    duration, total_frames, bars, bass_arr, trim_start_sec, kept_segments, removed_gaps = _analyze_audio(audio_path, ffmpeg_bin, fps=fps, num_bars=num_bars)

    raw_kfs = meta.get("keyframes") or []
    keyframes = []
    for kf in raw_kfs:
        nk = dict(kf)
        nk["t"] = _remap_time_after_cuts(float(kf.get("t", 0.0)), trim_start_sec, removed_gaps)
        keyframes.append(nk)
    if transition_sec is not None and transition_sec > 0.0:
        transition_sec = max(0.5, _remap_time_after_cuts(float(transition_sec), trim_start_sec, removed_gaps))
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

    vinyl_a = _prepare_vinyl_disc(img_a, int(card_size * 1.16))
    vinyl_b = _prepare_vinyl_disc(img_b, int(card_size * 1.16)) if has_b else vinyl_a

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
        resolved_hook = "Wait for the result..." if has_b else f"{a_title} — Live DJ Edit"

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    tmp_out = output_path + ".tmp.mp4"

    ff_cmd = [
        ffmpeg_bin, "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{width}x{height}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
    ]
    fade_out_st = max(0.0, duration - 1.2)
    if len(kept_segments) > 1:
        fc_parts = []
        cat_inputs = []
        for idx_s, (s_seg, e_seg) in enumerate(kept_segments):
            fc_parts.append(f"[1:a]atrim=start={s_seg:.4f}:end={e_seg:.4f},asetpts=PTS-STARTPTS[a{idx_s}]")
            cat_inputs.append(f"[a{idx_s}]")
        fc_str = ";".join(fc_parts) + f";{''.join(cat_inputs)}concat=n={len(kept_segments)}:v=0:a=1,afade=t=out:st={fade_out_st:.2f}:d=1.2,apad=pad_dur={outro_sec:.2f}[aout]"
        ff_cmd.extend([
            "-i", audio_path,
            "-filter_complex", fc_str,
            "-map", "0:v", "-map", "[aout]",
            "-t", f"{duration + outro_sec:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "320k",
            "-movflags", "+faststart",
            tmp_out,
        ])
    else:
        if trim_start_sec > 0.0:
            ff_cmd.extend(["-ss", f"{trim_start_sec:.3f}"])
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

            # 2. Top Hardware Telemetry Header (Zero floating pills)
            is_mixing = has_b and (0.06 < cf_eased < 0.94)
            accent_now = _lerp_color(accent_a, accent_b, cf_eased)
            margin_x = 56 if aspect_norm == "landscape" else 44
            top_y = 26 if aspect_norm == "landscape" else 46
            canvas.alpha_composite(logo_mini, (margin_x, top_y))
            brand_txt = "SOUNDPAD STUDIO  //  LIVE MIX"
            draw.text((margin_x + logo_mini.width + 10, top_y + 5), brand_txt, font=font_badge, fill=(228, 232, 240, 245))

            next_drop_rem = min((m_sec - t for m_sec in active_markers if 0.0 < (m_sec - t) <= 3.0), default=None)
            if next_drop_rem is not None:
                led_col = (255, 107, 43) if int(t * 6) % 2 == 0 else (245, 158, 11)
                status_txt = f"DROP  -{next_drop_rem:.1f}s"
                st_fill = (254, 240, 138, 255)
            elif is_mixing:
                led_col = (255, 107, 43)
                status_txt = "MIX  A▸B"
                st_fill = (255, 180, 95, 255)
            else:
                led_col = accent_now
                status_txt = "CH-A" if (cf_eased < 0.5 or not has_b) else "CH-B"
                st_fill = (228, 232, 240, 235)

            stw = draw.textlength(status_txt, font=font_mono)
            rx_end = width - margin_x
            draw.text((rx_end - stw, top_y + 6), status_txt, font=font_mono, fill=st_fill)
            led_x = int(rx_end - stw - 18)
            led_y = top_y + 11
            draw.rectangle([led_x - 2, led_y - 2, led_x + 10, led_y + 10], fill=(*led_col, 65))
            draw.rectangle([led_x, led_y, led_x + 8, led_y + 8], fill=(*led_col, 255))

            # Machined hairline seam below header
            seam_top_y = top_y + 38
            draw.line([(margin_x, seam_top_y), (width - margin_x, seam_top_y)], fill=(255, 255, 255, 28), width=1)

            # 2b. Clean Editorial Hook Text (No pill box, fades smoothly)
            if t < 3.8 and resolved_hook and next_drop_rem is None:
                hook_alpha = min(1.0, t / 0.35) if t < 0.35 else (max(0.0, (3.8 - t) / 0.55) if t > 3.25 else 1.0)
                if hook_alpha > 0.02:
                    max_hw = (width // 2 - margin_x) if aspect_norm == "landscape" else (width - margin_x * 2 - 24)
                    hk_txt = _truncate_text(draw, resolved_hook.upper(), font_sub, max_hw)
                    hk_y = seam_top_y + 14 + int((1.0 - hook_alpha) * -4)
                    a_txt = int(round(240 * hook_alpha))
                    draw.text((margin_x, hk_y), "▸", font=font_sub, fill=(255, 107, 43, a_txt))
                    draw.text((margin_x + 20, hk_y), hk_txt, font=font_sub, fill=(238, 242, 248, a_txt))

            # 3. Turntable Platter + Picture-Disc Vinyl + Lift & Swap Transition + Tonearm
            _draw_platter_base(draw, cover_x, cover_y, card_size, t, accent_now)
            pulse = 1.0 + bass_val * 0.032
            vinyl_deg = (t * 44.0) % 360.0

            if not has_b or cf_eased <= 0.01:
                _paste_vinyl_record(canvas, vinyl_a, cover_x, cover_y, vinyl_deg, scale=pulse, alpha=1.0)
                arm_park = 0.0
            elif cf_eased >= 0.99:
                _paste_vinyl_record(canvas, vinyl_b, cover_x, cover_y, vinyl_deg + 35.0, scale=pulse, alpha=1.0)
                arm_park = 0.0
            else:
                if cf_eased < 0.5:
                    p = _smoothstep(cf_eased * 2.0)
                    arm_park = _smoothstep(min(1.0, cf_eased * 4.5))
                    lift_scale = pulse * (1.0 + 0.07 * math.sin(p * math.pi))
                    dx = -p * 340.0
                    dy = -p * 110.0
                    alpha = max(0.0, 1.0 - max(0.0, (p - 0.50) / 0.50))
                    _paste_vinyl_record(canvas, vinyl_a, cover_x + dx, cover_y + dy, vinyl_deg, scale=lift_scale, alpha=alpha)
                else:
                    p = _smoothstep((cf_eased - 0.5) * 2.0)
                    arm_park = _smoothstep(min(1.0, (1.0 - cf_eased) * 4.5))
                    drop_scale = pulse * (1.0 + 0.07 * (1.0 - p))
                    dx = (1.0 - p) * 340.0
                    dy = -(1.0 - p) * 110.0
                    alpha = min(1.0, p / 0.40)
                    _paste_vinyl_record(canvas, vinyl_b, cover_x + dx, cover_y + dy, vinyl_deg + 35.0, scale=drop_scale, alpha=alpha)

            _draw_tonearm(draw, cover_x, cover_y, card_size, t, arm_park=arm_park)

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

            if aspect_norm == "landscape":
                # --- LANDSCAPE (16:9): Flush Right Hardware Console ---
                tx = 600
                tx1 = width - margin_x
                max_tw = tx1 - tx
                con_y0 = seam_top_y + 22
                con_y1 = 602
                draw.line([(tx - 24, con_y0), (tx - 24, con_y1)], fill=(255, 255, 255, 24), width=1)

                # Deck stencil label (sharp tag, no pill)
                draw.rectangle([tx, con_y0 + 4, tx + 8, con_y0 + 18], fill=(*deck_col, 255))
                draw.text((tx + 16, con_y0 + 2), deck_lbl, font=font_mono, fill=(*deck_col, 240))

                # 2-line wrapped Title & Artist
                t_lines = _wrap_text(draw, show_t, font_title, max_tw, max_lines=2)
                ty = con_y0 + 34
                for li, line_txt in enumerate(t_lines):
                    draw.text((tx, ty + li * 48), line_txt, font=font_title, fill=(248, 250, 255, 255))
                ar_y = ty + len(t_lines) * 48 + 8
                ar_str = _truncate_text(draw, show_ar, font_artist, max_tw)
                draw.text((tx, ar_y), ar_str, font=font_artist, fill=(168, 176, 192, 235))

                if is_mixing:
                    next_txt = _truncate_text(draw, f"▸  {cur_a_t}  →  {cur_b_t}", font_sub, max_tw)
                    draw.text((tx, ar_y + 40), next_txt, font=font_sub, fill=(255, 145, 70, 245))

                # Segmented Hardware LED VU Spectrum
                _draw_led_spectrum(draw, tx, con_y1 - 86, max_tw, 114, bar_vals, accent_now)

                # Machined Crossfader Slot
                if has_b:
                    _draw_crossfader_rail(draw, tx, tx1, con_y1 - 28, cf_eased, accent_a, accent_b, font_mono)

                bar_x0, bar_x1, bar_y = margin_x, width - margin_x, 650
            else:
                # --- VERTICAL (9:16): Flush Teenage Engineering / MPC Hardware Console (115px bottom safe-zone) ---
                tx = margin_x
                tx1 = width - margin_x
                max_tw = tx1 - tx
                con_y0 = 696
                con_y1 = height - 115

                # Machined horizontal seam line above console
                draw.line([(tx, con_y0), (tx1, con_y0)], fill=(255, 255, 255, 32), width=1)

                # Deck stencil tag (left) + BPM/Live tag (right)
                draw.rectangle([tx, con_y0 + 20, tx + 8, con_y0 + 34], fill=(*deck_col, 255))
                draw.text((tx + 16, con_y0 + 18), deck_lbl, font=font_mono, fill=(*deck_col, 245))
                if is_mixing:
                    mix_tag = _truncate_text(draw, f"{cur_a_t}  →  {cur_b_t}", font_sub, max_tw - 130)
                    mw = draw.textlength(mix_tag, font=font_sub)
                    draw.text((tx1 - mw, con_y0 + 17), mix_tag, font=font_sub, fill=(255, 145, 70, 245))

                # Bold Left-Aligned Track Title & Artist
                t_lines = _wrap_text(draw, show_t, font_title, max_tw, max_lines=2)
                ty = con_y0 + 50
                for li, line_txt in enumerate(t_lines):
                    draw.text((tx, ty + li * 46), line_txt, font=font_title, fill=(248, 250, 255, 255))
                ar_y = ty + len(t_lines) * 46 + 6
                ar_str = _truncate_text(draw, show_ar, font_artist, max_tw)
                draw.text((tx, ar_y), ar_str, font=font_artist, fill=(168, 176, 192, 235))

                # Segmented Hardware LED VU Spectrum
                _draw_led_spectrum(draw, tx, con_y1 - 150, max_tw, 126, bar_vals, accent_now)

                # Machined Crossfader Slot
                if has_b:
                    _draw_crossfader_rail(draw, tx, tx1, con_y1 - 92, cf_eased, accent_a, accent_b, font_mono)

                bar_x0, bar_x1, bar_y = tx, tx1, con_y1 - 40

            # Shared Technical Scrub Ruler + Transition Cue Notch
            prog = max(0.0, min(1.0, t / max(0.1, duration)))
            fill_x = int(bar_x0 + (bar_x1 - bar_x0) * prog)
            draw.rectangle([bar_x0, bar_y, bar_x1, bar_y + 3], fill=(42, 46, 56, 255))
            if fill_x > bar_x0 + 2:
                draw.rectangle([bar_x0, bar_y, fill_x, bar_y + 3], fill=(*accent_now, 245))
            for m_sec in active_markers:
                mx = int(bar_x0 + (bar_x1 - bar_x0) * max(0.0, min(1.0, m_sec / max(0.1, duration))))
                draw.polygon([(mx - 5, bar_y - 8), (mx + 5, bar_y - 8), (mx, bar_y - 1)], fill=(255, 107, 43, 255))
            draw.rectangle([fill_x - 3, bar_y - 5, fill_x + 3, bar_y + 8], fill=(248, 250, 255, 255))

            t_left = _fmt_time(t)
            t_right = _fmt_time(duration)
            draw.text((bar_x0, bar_y + 12), t_left, font=font_mono, fill=(175, 184, 200, 225))
            rw = draw.textlength(t_right, font=font_mono)
            draw.text((bar_x1 - rw, bar_y + 12), t_right, font=font_mono, fill=(175, 184, 200, 225))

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

            pos_w = int(odraw.textlength(pill_os, font=font_badge)) + 44
            pos_y = cy_logo + logo_outro.height // 2 + 88 + slide_y
            pulse_glow = 0.5 + 0.5 * math.sin(oi * 0.22)
            px0_o = int(center_x - pos_w / 2)
            odraw.rectangle(
                [px0_o, pos_y, px0_o + pos_w, pos_y + 36],
                fill=(22, 24, 30, int(round(220 * ease))),
                outline=(34, 211, 138, int(round((140 + 80 * pulse_glow) * ease))),
                width=2,
            )
            odraw.rectangle([px0_o + 12, pos_y + 13, px0_o + 20, pos_y + 21], fill=(34, 211, 138, txt_a))
            odraw.text((px0_o + 30, pos_y + 7), pill_os, font=font_badge, fill=(240, 253, 244, txt_a))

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
