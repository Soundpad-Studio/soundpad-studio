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
import sys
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
            font = ImageFont.truetype(path, size=size)
        except OSError:
            return ImageFont.load_default()
        if bold:
            try:  # SF tek dosyada bütün ağırlıkları taşıyor; kalın ayrıca seçilmeli
                font.set_variation_by_name("Bold")
            except (OSError, ValueError):
                pass  # değişken font değil: kalın dosya zaten seçildi
        return font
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
            req = urllib.request.Request(url, headers={"User-Agent": "SoundpadStudio"})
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
    bg = bg.convert("RGB")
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

    return bg


def _soft(edge: float, r: np.ndarray, px: float) -> np.ndarray:
    """1 inside radius `edge`, 0 outside, with a one-pixel soft border."""
    return np.clip((edge - r) / px + 0.5, 0.0, 1.0)


def _polar_grid(size: int) -> tuple[np.ndarray, np.ndarray]:
    ax = (np.arange(size) + 0.5) / size * 2.0 - 1.0
    x, y = np.meshgrid(ax, ax)
    return np.hypot(x, y), np.arctan2(y, x)


def _rgba(rgb: np.ndarray, alpha: np.ndarray) -> Image.Image:
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0.0, 1.0) * 255.0]).astype(np.uint8), "RGBA")


class _Turntable:
    """Tek kameradan görülen 3B pikap. Birim: tabla yarıçapı; x sağa, y izleyiciye, z yukarı."""

    ELEV = 0.805  # kameranın yüksekliği (radyan)
    DIST = 6.0
    DISC_R = 0.94
    LABEL_R = 0.64  # kapak resminin plak içindeki yarıçapı
    PLATTER_Z = 0.085
    PIVOT = (1.03, -0.80)
    DOTS = 72
    PHASES = 8

    def __init__(self, cx: float, cy: float, radius: float):
        self.cx, self.cy, self.radius = cx, cy, radius
        self.tex = int(radius * 2.2)
        self.light = self._make_light()
        r, _ = _polar_grid(160)
        self.shadow = _rgba(np.zeros((160, 160, 3)), np.clip((0.95 - r) / 0.35, 0.0, 1.0) ** 1.4)
        r, _ = _polar_grid(self.tex)
        self.edge = _rgba(np.full((*r.shape, 3), 6.0), _soft(0.995, r, 2.0 / self.tex))
        self._rest = None
        self.deck = self._make_deck()
        self.platters = [self._make_platter(i / self.PHASES) for i in range(self.PHASES)]
        glow_r, _ = _polar_grid(128)
        self.glow = Image.fromarray((np.clip(1.0 - glow_r, 0.0, 1.0) ** 2.2 * 255).astype(np.uint8), "L")

    # ---- kamera ----
    def project(self, x, y, z=0.0, view=None):
        cx, cy, radius, elev = view or (self.cx, self.cy, self.radius, self.ELEV)
        k = self.DIST * radius / (self.DIST - (y * math.cos(elev) + z * math.sin(elev)))
        return cx + x * k, cy + (y * math.sin(elev) - z * math.cos(elev)) * k

    @staticmethod
    def _warp(img: Image.Image, quad, resample=Image.Resampling.BICUBIC):
        """Map the image corners (TL, TR, BR, BL) to screen points; returns the image and its position."""
        x0, y0 = math.floor(min(p[0] for p in quad)) - 1, math.floor(min(p[1] for p in quad)) - 1
        x1, y1 = math.ceil(max(p[0] for p in quad)) + 1, math.ceil(max(p[1] for p in quad)) + 1
        w, h = img.size
        rows, rhs = [], []
        for (sx, sy), (ix, iy) in zip(quad, ((0, 0), (w, 0), (w, h), (0, h))):
            ox, oy = sx - x0, sy - y0
            rows += [[ox, oy, 1, 0, 0, 0, -ix * ox, -ix * oy], [0, 0, 0, ox, oy, 1, -iy * ox, -iy * oy]]
            rhs += [ix, iy]
        coeffs = tuple(np.linalg.solve(np.array(rows, dtype=float), np.array(rhs, dtype=float)))
        return img.transform((x1 - x0, y1 - y0), Image.Transform.PERSPECTIVE, coeffs, resample=resample), (x0, y0)

    def _plane(self, img, cx, cy, z, half, tilt=0.0, view=None, deg=0.0, resample=Image.Resampling.BILINEAR):
        """Draw a square texture lying on the scene, turned by `deg` and tilted towards the camera."""
        a = math.radians(deg)
        quad = []
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x, y = half * (dx * math.cos(a) - dy * math.sin(a)), half * (dx * math.sin(a) + dy * math.cos(a))
            quad.append(self.project(cx + x, cy + y * math.cos(tilt), z + y * math.sin(tilt), view))
        return self._warp(img, quad, resample)

    # ---- dokular (bir kez üretilir) ----
    def make_disc(self, cover: Image.Image) -> Image.Image:
        """Black grooved record with the cover as a large label."""
        n = self.tex
        r, a = _polar_grid(n)
        px = 2.0 / n
        rng = np.random.default_rng(7)
        noise = np.interp(r, np.linspace(0, 1, n // 5), rng.normal(size=n // 5))
        tone = 15.0 + 4.5 * noise + 2.5 * np.sin(3 * a + r * 9.0)
        for gap in (0.71, 0.79, 0.885):  # parça araları
            tone -= 9.0 * np.exp(-((r - gap) / 0.006) ** 2)
        tone = np.where(r > 0.955, 17.0, tone) + 46.0 * np.exp(-((r - 0.985) / 0.007) ** 2)
        rgb = np.dstack([tone, tone, tone * 1.1 + 1.0])
        side = int(round(n * self.LABEL_R))
        art = np.zeros((n, n, 3))
        o = (n - side) // 2
        art[o:o + side, o:o + side] = np.asarray(cover.convert("RGB").resize((side, side), Image.Resampling.LANCZOS), dtype=float)
        m = _soft(self.LABEL_R - 0.008, r, px)[..., None]
        rgb = rgb * (1 - m) + art * m
        rgb += 70.0 * (np.exp(-((r - self.LABEL_R) / 0.005) ** 2))[..., None]
        return _rgba(rgb, _soft(0.995, r, px))

    def _make_light(self) -> Image.Image:
        """Işık yansıması: plak döner, bu katman sabit kalır."""
        r, a = _polar_grid(self.tex)
        lobe = np.abs(np.cos(a + 0.95))
        rng = np.random.default_rng(3)
        lines = np.interp(r, np.linspace(0, 1, self.tex // 4), rng.uniform(0.55, 1.0, size=self.tex // 4))
        groove = (0.50 * lobe ** 26 + 0.16 * np.abs(np.cos(a + 0.45)) ** 60 + 0.05 * lobe ** 4) * lines
        art = 0.13 * lobe ** 7
        edge = _soft(self.LABEL_R, r, 2.0 / self.tex)
        alpha = (groove * (1 - edge) + art * edge) * _soft(0.985, r, 2.0 / self.tex)
        return _rgba(np.full((*r.shape, 3), (226.0, 233.0, 255.0)), alpha)

    def _make_deck(self):
        hw, y0, y1 = 1.22, -1.12, 1.16
        u = self.radius * 2.0  # doku pikseli / birim
        w, h = int(2 * hw * u), int((y1 - y0) * u)
        rng = np.random.default_rng(11)
        streaks = np.asarray(Image.fromarray(rng.normal(128, 40, (h, w // 70)).clip(0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=float) - 128.0
        gx, gy = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h))
        tone = 40.0 + streaks * 0.07 + 26.0 * np.exp(-((gx * 0.8 + gy - 0.42) / 0.30) ** 2) - 14.0 * gy
        dist = np.hypot((gx * 2 - 1) * hw, y0 + gy * (y1 - y0))
        tone *= 1.0 - 0.62 * np.clip((1.11 - dist) / 0.10, 0.0, 1.0)  # tablanın çevresindeki gölge
        img = Image.fromarray(np.dstack([tone, tone * 1.02, tone * 1.10]).clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
        d = ImageDraw.Draw(img)

        def box(x, y, hx, hy):
            return [(x - hx + hw) * u, (y - hy - y0) * u, (x + hx + hw) * u, (y + hy - y0) * u]

        def knob(x, y, rad, tones):
            for i, c in enumerate(tones):
                k = rad * (1 - i * 0.16)
                d.ellipse(box(x, y, k, k), fill=(c, c + 1, c + 5, 255))
        knob(*self.PIVOT, 0.205, (12, 70, 44, 30, 36))
        knob(-0.93, 0.67, 0.062, (12, 84, 58, 26))
        d.rounded_rectangle(box(-1.06, 0.99, 0.095, 0.095), radius=0.025 * u, fill=(14, 15, 19, 255))
        d.rounded_rectangle(box(-1.06, 0.985, 0.080, 0.080), radius=0.02 * u, fill=(92, 96, 106, 255))
        d.rounded_rectangle(box(-1.06, 0.98, 0.070, 0.070), radius=0.018 * u, fill=(70, 73, 83, 255))
        for x in (-0.885, -0.765):
            d.rounded_rectangle(box(x, 1.045, 0.045, 0.034), radius=0.01 * u, fill=(16, 17, 21, 255))
            d.rounded_rectangle(box(x, 1.040, 0.037, 0.026), radius=0.008 * u, fill=(62, 65, 74, 255))
        d.rounded_rectangle(box(1.09, 0.78, 0.022, 0.27), radius=0.02 * u, fill=(10, 11, 14, 255))
        for i in range(9):
            y = 0.54 + i * 0.06
            d.line([box(1.13, y, 0, 0)[:2], box(1.155 + 0.02 * (i == 4), y, 0, 0)[:2]], fill=(120, 125, 138, 255), width=2)
        d.rounded_rectangle(box(1.09, 0.80, 0.062, 0.040), radius=0.012 * u, fill=(150, 155, 166, 255))
        d.rectangle(box(1.09, 0.80, 0.062, 0.005), fill=(24, 25, 30, 255))
        font = _load_font(int(0.075 * u), bold=True)
        label = "SOUNDPAD STUDIO"
        x, y = box(0.96, 1.055, 0, 0)[:2]
        d.text((x - d.textlength(label, font=font), y - 0.045 * u), label, font=font, fill=(150, 156, 170, 255))
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([1, 1, w - 2, h - 2], radius=int(0.07 * u), fill=255)
        rim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(rim).rounded_rectangle([2, 2, w - 3, h - 3], radius=int(0.07 * u), outline=(190, 198, 214, 120), width=3)
        img.alpha_composite(rim)
        img.putalpha(mask)

        quad = [self.project(x, y) for x, y in ((-hw, y0), (hw, y0), (hw, y1), (-hw, y1))]
        # Ön yüz ve yerdeki gölge, gövdeyle aynı katmanda
        low = [self.project(x, y1, -0.15) for x in (hw, -hw)]
        pad = int(self.radius * 0.28)
        lx0, ly0 = int(min(p[0] for p in quad)) - pad, int(quad[0][1]) - pad
        lx1, ly1 = int(max(p[0] for p in quad)) + pad, int(low[0][1]) + pad
        ss = 2
        layer = Image.new("RGBA", ((lx1 - lx0) * ss, (ly1 - ly0) * ss), (0, 0, 0, 0))
        at = lambda p, dx=0, dy=0: ((p[0] - lx0 + dx) * ss, (p[1] - ly0 + dy) * ss)  # noqa: E731
        ImageDraw.Draw(layer).polygon([at(quad[0], 10, 24), at(quad[1], -10, 24), at(low[0], 0, 14), at(low[1], 0, 14)], fill=(0, 0, 0, 190))
        layer = layer.filter(ImageFilter.GaussianBlur(self.radius * 0.07 * ss))
        ld = ImageDraw.Draw(layer)
        inset = self.radius * 0.05
        steps = 24
        for i in range(steps):
            f0, f1 = i / steps, (i + 1) / steps
            c = int(58 - 40 * f0)
            row = [(quad[3][0] + (low[1][0] - quad[3][0]) * f + inset, quad[3][1] - 3 + (low[1][1] - quad[3][1]) * f) for f in (f0, f1)]
            right = [(quad[2][0] + (low[0][0] - quad[2][0]) * f - inset, yy) for f, (_, yy) in zip((f0, f1), row)]
            ld.polygon([at(row[0]), at(right[0]), at(right[1]), at(row[1])], fill=(c, c + 1, c + 6, 255))
        for x in (-0.95, 0.95):  # ayaklar
            fx, fy = self.project(x, y1, -0.15)
            ld.rounded_rectangle([*at((fx, fy), -24, -2), *at((fx, fy), 24, 9)], radius=8, fill=(9, 10, 12, 255))
        top, pos = self._warp(img, quad)
        layer = layer.reduce(ss)
        layer.alpha_composite(top, (pos[0] - lx0, pos[1] - ly0))
        return layer, (lx0, ly0)

    def _make_platter(self, phase: float):
        """Metal tabla: yan yüzünde dönen strobe noktaları, üstünde kauçuk mat."""
        ss = 3
        pts = [self.project(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, 64)]
        x0, y0 = int(min(p[0] for p in pts)) - 6, int(min(p[1] for p in pts)) - 24
        x1, y1 = int(max(p[0] for p in pts)) + 6, int(max(p[1] for p in pts)) + 6
        img = Image.new("RGBA", ((x1 - x0) * ss, (y1 - y0) * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        at = lambda a, z, r=1.0: tuple((p - o) * ss for p, o in zip(self.project(r * math.cos(a), r * math.sin(a), z), (x0, y0)))  # noqa: E731
        z1 = self.PLATTER_Z
        n = 360
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1.4) / n
            shine = 62 + 110 * max(0.0, math.cos(a0 - 2.1)) ** 10 + 70 * max(0.0, math.cos(a0 - 0.75)) ** 18
            c = int(min(235, shine))
            d.polygon([at(a0, 0), at(a1, 0), at(a1, z1), at(a0, z1)], fill=(c, c + 2, min(255, c + 8), 255))
        step = 2 * math.pi / self.DOTS
        for i in range(self.DOTS):
            a = (i + phase) * step
            if math.sin(a) < -0.15:
                continue
            for z, k in ((0.060, 0.30), (0.028, 0.20)):
                d.polygon([at(a - step * k, z - 0.009), at(a + step * k, z - 0.009), at(a + step * k, z + 0.009), at(a - step * k, z + 0.009)], fill=(20, 21, 26, 255))
        ring = [at(a, z1) for a in np.linspace(0, 2 * math.pi, 240)]
        d.polygon(ring, fill=(120, 125, 136, 255))
        for k, c in ((0.985, 92), (0.965, 14), (0.955, 22)):
            d.polygon([at(a, z1, k) for a in np.linspace(0, 2 * math.pi, 240)], fill=(c, c + 1, c + 4, 255))
        for k in np.linspace(0.16, 0.92, 14):
            d.line([at(a, z1, k) for a in np.linspace(0, 2 * math.pi, 200)], fill=(33, 35, 41, 255), width=ss)
        return img.reduce(ss), (x0, y0)

    # ---- kare çizimi ----
    @staticmethod
    def _put(canvas, layer, pos):
        canvas.paste(layer, pos, layer)

    def draw_disc(self, canvas, disc, deg, x=0.0, y=0.0, z=0.0, tilt=0.0, view=None, light_deg=0.0):
        top = z + self.PLATTER_Z + 0.02
        if view is not None:
            around, light = [], self._plane(self.light, x, y, top, self.DISC_R, tilt, view, light_deg)
        elif (x, y, z, tilt) == (0.0, 0.0, 0.0, 0.0):  # duran plakta yalnızca yüzey değişir
            if self._rest is None:
                self._rest = self._around(x, y, z, tilt), self._plane(self.light, x, y, top, self.DISC_R)
            around, light = self._rest
        else:
            around, light = self._around(x, y, z, tilt), self._plane(self.light, x, y, top, self.DISC_R, tilt)
        for layer, pos in around:
            self._put(canvas, layer, pos)
        self._put(canvas, *self._plane(disc, x, y, top, self.DISC_R, tilt, view, deg, Image.Resampling.BICUBIC))
        self._put(canvas, *light)

    def _around(self, x, y, z, tilt):
        """Plağın tablaya düşen gölgesi ve kalınlığı."""
        fade = 0.75 - min(0.5, z * 0.5)
        shadow, pos = self._plane(self.shadow, x + 0.04 + z * 0.12, y + 0.04 + z * 0.35, self.PLATTER_Z, self.DISC_R * (1.06 + z * 0.25))
        shadow.putalpha(shadow.getchannel("A").point(lambda v: int(v * fade)))
        return (shadow, pos), self._plane(self.edge, x, y, z + self.PLATTER_Z + 0.002, self.DISC_R, tilt)

    def draw_deck(self, canvas, accent, glow: float, platter_deg: float):
        g = int(self.radius * 3.4)
        halo = self.glow.resize((g, g), Image.Resampling.BILINEAR).point(lambda v: int(v * (0.16 + 0.22 * glow)))
        canvas.paste(Image.new("RGB", (g, g), accent), (int(self.cx - g / 2), int(self.cy - g / 2)), halo)
        self._put(canvas, *self.deck)
        step = 360.0 / self.DOTS
        self._put(canvas, *self.platters[int(platter_deg % step / step * self.PHASES) % self.PHASES])
        # Strobe lambası tablanın kenarına vuruyor
        lx, ly = self.project(-0.90, 0.645, 0.05)
        s = int(self.radius * 0.36)
        spot = self.glow.resize((s, s), Image.Resampling.BILINEAR).point(lambda v: int(v * (0.55 + 0.45 * glow)))
        canvas.paste(Image.new("RGB", (s, s), accent), (int(lx - s / 2), int(ly - s / 2)), spot)

    def draw_arm(self, canvas, progress: float, park: float):
        """S kollu pikap kolu. progress: plak boyunca içe kayma, park: 0 plakta, 1 yerinde."""
        ss, unit = 3, self.radius
        px, py = self.PIVOT
        base, length = math.hypot(px, py), 1.22
        reach = 0.90 - 0.20 * progress
        reach += (1.13 - reach) * _smoothstep(min(1.0, park * 1.6 - 0.6) if park > 0.375 else 0.0)
        phi = math.acos((base ** 2 + length ** 2 - reach ** 2) / (2 * base * length))
        ang = math.atan2(-py, -px) - phi
        lift = 0.10 * _smoothstep(park * 2.5)
        c, s = math.cos(ang), math.sin(ang)
        x0, y0 = [int(v) for v in self.project(0.02, -1.25, 0.3)]
        x1, y1 = [int(v) for v in self.project(1.40, 0.80)]
        w, h = x1 - x0, y1 - y0

        def pt(along, side, z):
            x, y = px + c * along - s * side, py + s * along + c * side
            return tuple((p - o) * ss for p, o in zip(self.project(x, y, z), (x0, y0)))

        def height(along):
            return 0.17 + (0.135 - 0.17) * max(0.0, along) / length + lift * max(0.0, along) / length

        tube_end = length - 0.17
        spine = [(tube_end * i / 28, 0.055 * math.sin(2 * math.pi * i / 28) * (1 - 0.3 * i / 28)) for i in range(29)]
        # Kafa, oluğa teğet olacak şekilde içe açılı
        head = [(tube_end, 0.0), (length + 0.015, 0.075)]
        shadow = Image.new("L", (w * ss, h * ss), 0)
        sd = ImageDraw.Draw(shadow)
        ground = 0.10
        off = 0.05 + lift * 0.5
        sd.line([pt(a + off * 0.3, b - off, ground) for a, b in spine], fill=150, width=int(0.035 * unit * ss), joint="curve")
        sd.line([pt(a + off * 0.3, b - off, ground) for a, b in head], fill=170, width=int(0.085 * unit * ss))
        shadow = shadow.reduce(ss).filter(ImageFilter.GaussianBlur(2.5 + lift * 25))
        canvas.paste(Image.new("RGB", (w, h), (0, 0, 0)), (x0, y0), shadow)

        arm = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(arm)

        def rod(a0, a1, width, tones, z=0.17):
            """Silindir: üst üste daralan çizgilerle yuvarlak yüzey."""
            for share, shift, tone in tones:
                d.line([pt(a0, shift * width, z), pt(a1, shift * width, z)], fill=(tone, min(255, tone + 2), min(255, tone + 8), 255), width=max(1, int(width * share * unit * ss)))
        metal = ((1.0, 0.0, 40), (0.82, -0.04, 96), (0.5, 0.10, 168), (0.18, 0.18, 238))
        dark = ((1.0, 0.0, 16), (0.84, 0.0, 44), (0.45, 0.12, 78), (0.14, 0.20, 168))
        rest = self.project(1.03, 0.36)  # kol dayanağı
        rx, ry = (rest[0] - x0) * ss, (rest[1] - y0) * ss
        d.rounded_rectangle([rx - 11 * ss, ry - 15 * ss, rx + 11 * ss, ry + 2 * ss], radius=3 * ss, fill=(22, 23, 28, 255))
        d.rounded_rectangle([rx - 8 * ss, ry - 15 * ss, rx + 8 * ss, ry - 10 * ss], radius=2 * ss, fill=(86, 90, 100, 255))
        for width, tone in ((0.170, 18), (0.150, 46), (0.060, 84)):  # milin gövdesi
            d.line([pt(0.0, 0.0, 0.0), pt(0.0, 0.0, 0.17)], fill=(tone, tone + 1, tone + 5, 255), width=int(width * unit * ss))
        rod(-0.12, 0.0, 0.055, metal)
        rod(-0.30, -0.12, 0.150, dark)
        rod(-0.17, -0.145, 0.152, metal)
        line = [pt(a, b, height(a)) for a, b in spine]
        for width, shift, tone in ((0.040, 0, 34), (0.032, 0, 118), (0.019, -0.006, 188), (0.007, -0.010, 250)):
            d.line([(x + shift * unit * ss, y + shift * unit * ss) for x, y in line], fill=(tone, min(255, tone + 2), min(255, tone + 7), 255), width=max(1, int(width * unit * ss)), joint="curve")
        gx, gy = pt(0.0, 0.0, 0.17)
        for k, tone in ((0.092, 20), (0.080, 78), (0.062, 40), (0.030, 190), (0.022, 120)):
            d.ellipse([gx - k * unit * ss, gy - k * 0.78 * unit * ss, gx + k * unit * ss, gy + k * 0.78 * unit * ss], fill=(tone, tone + 1, tone + 6, 255))
        hz = height(length)
        (a0, b0), (a1, b1) = head
        for width, tone, z in ((0.098, 12, hz - 0.02), (0.090, 58, hz), (0.066, 34, hz)):
            d.line([pt(a0, b0, z), pt(a1, b1, z)], fill=(tone, tone + 1, tone + 5, 255), width=int(width * unit * ss))
        d.line([pt(a0 - 0.02, b0 - 0.004, hz), pt(a0 + 0.03, b0 + 0.012, hz)], fill=(205, 210, 222, 255), width=int(0.05 * unit * ss))
        d.line([pt(a0 + 0.10, b0 - 0.005, hz), pt(a0 + 0.12, b0 - 0.085, hz + 0.02)], fill=(225, 230, 240, 255), width=int(0.012 * unit * ss))
        d.line([pt(a1 - 0.03, b1 - 0.045, hz), pt(a1 - 0.005, b1 + 0.03, hz)], fill=(255, 107, 43, 255), width=int(0.020 * unit * ss))
        arm = arm.reduce(ss)
        canvas.paste(arm, (x0, y0), arm)

    def draw(self, canvas, accent, glow, platter_deg, discs, degs, swap, progress):
        """swap: 0 ilk plak yerinde, 1 ikinci plak yerinde; arası plak değişimi."""
        def part(a, b):
            return _smoothstep((swap - a) / (b - a))
        self.draw_deck(canvas, accent, glow, platter_deg)
        sx, sy = self.project(0, 0, self.PLATTER_Z + 0.05)
        pin = self.radius * 0.019

        def spindle():
            d = ImageDraw.Draw(canvas)
            bx, by = self.project(0, 0, self.PLATTER_Z)
            d.line([(bx, by), (sx, sy)], fill=(150, 155, 168), width=int(pin * 1.9))
            d.ellipse([sx - pin, sy - pin * 0.8, sx + pin, sy + pin * 0.8], fill=(236, 240, 248))
        up, out = part(0.12, 0.42), part(0.24, 0.60)
        inn, down = part(0.42, 0.78), part(0.60, 0.88)
        spindle()
        if out < 1.0:
            self.draw_disc(canvas, discs[0], degs[0], x=-2.7 * out, z=0.55 * up, tilt=-0.45 * up)
        if inn > 0.0:
            self.draw_disc(canvas, discs[1], degs[1], y=-3.3 * (1 - inn), z=1.0 * (1 - down), tilt=0.55 * (1 - down))
        if up == 0.0 or down == 1.0:
            spindle()
        self.draw_arm(canvas, progress, part(0.0, 0.20) - part(0.84, 1.0))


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


def _draw_crossfader_rail(
    draw: ImageDraw.ImageDraw,
    x0: int,
    x1: int,
    y: int,
    cf: float,
    accent_a: tuple[int, int, int],
    accent_b: tuple[int, int, int],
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

    center_x = width * 0.5
    cover_x = (width * 0.245) if aspect_norm == "landscape" else center_x
    cover_y = (height * 0.49) if aspect_norm == "landscape" else (height * 0.325)
    table = _Turntable(cover_x, cover_y, card_size * (0.53 if aspect_norm == "landscape" else 0.56))
    discs = [table.make_disc(img_a), table.make_disc(img_b) if has_b else None]

    font_badge = _load_font(18 if aspect_norm == "landscape" else 20, bold=True)
    font_title = _load_font(42 if aspect_norm == "landscape" else 40, bold=True)
    font_artist = _load_font(26 if aspect_norm == "landscape" else 27, bold=False)
    font_sub = _load_font(17 if aspect_norm == "landscape" else 19, bold=True)
    font_mono = _load_font(17 if aspect_norm == "landscape" else 19, bold=True)

    logo_mini = _load_studio_logo(30 if aspect_norm == "landscape" else 32)
    outro_sec = 3.6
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

    cf_display = 0.0
    cf_max_step = 1.0 / (2.8 * float(fps))
    swap = 0.0  # plak değişimi kendi hızında ilerler: crossfader ortada kalsa da tabla boş kalmaz
    disc_degs = [0.0, 0.0]
    platter_deg = 0.0
    track_frames = 0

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

            canvas = frame  # RGB: PIL saydam çizgileri yalnızca RGB tuvalde karıştırır
            draw = ImageDraw.Draw(canvas, "RGBA")

            # 2. Top Hardware Telemetry Header (Zero floating pills)
            is_mixing = has_b and (0.06 < cf_eased < 0.94)
            accent_now = _lerp_color(accent_a, accent_b, cf_eased)
            margin_x = 56 if aspect_norm == "landscape" else 44
            top_y = 26 if aspect_norm == "landscape" else 46
            canvas.paste(logo_mini, (margin_x, top_y), logo_mini)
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

            # 3. Turntable: the record swap follows the crossfader's side, the arm follows the track
            side_b = has_b and cf_eased > 0.5
            if f_idx == 0:
                swap = 1.0 if side_b else 0.0
            before = swap
            swap = min(1.0, swap + 1.0 / (2.0 * fps)) if side_b else max(0.0, swap - 1.0 / (2.0 * fps))
            if (before < 0.5) != (swap < 0.5):
                track_frames = 0
            track_frames += 1
            spin = 115.0 / fps * _smoothstep((f_idx + 1) / (0.9 * fps))
            platter_deg += spin
            disc_degs[0] += spin * (1.0 - 0.75 * _smoothstep(swap / 0.5))
            disc_degs[1] += spin * (1.0 - 0.75 * _smoothstep((1.0 - swap) / 0.5))
            needle = min(1.0, track_frames / max(1.0, total_frames * (0.6 if has_b else 1.0)))
            table.draw(canvas, accent_now, bass_val, platter_deg, discs, disc_degs, swap, needle)

            cur_a_t = snap.get("a_title") or a_title
            cur_a_ar = snap.get("a_artist") or a_artist
            cur_b_t = snap.get("b_title") or b_title
            cur_b_ar = snap.get("b_artist") or b_artist
            if swap < 0.5:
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

            last_main_rgb = canvas
            proc.stdin.write(canvas.tobytes())

            if progress_cb and (f_idx % 15 == 0 or f_idx == total_frames - 1):
                pct = 0.15 + 0.72 * ((f_idx + 1) / float(total_frames))
                progress_cb(pct, f"Video işleniyor ({int(pct * 100)}%)...")

        # 7. Outro: çalan plak kameraya döner, yavaşlar ve etiketi logoya dönüşür
        outro_bg = bg_b if swap >= 0.5 and has_b else bg_a
        last_i = 1 if swap >= 0.5 else 0
        logo = _load_studio_logo(600)
        label = Image.new("RGB", logo.size, logo.getpixel((300, 60))[:3])
        label.paste(logo.crop((72, 72, 528, 528)), (72, 72))  # yalnızca tuşlar: karenin kenarı yuvarlak etikette görünmesin
        logo_disc = table.make_disc(label)
        wide = aspect_norm == "landscape"
        end_view = (width * 0.27, height * 0.5, 214.0, math.pi / 2) if wide else (center_x, height * 0.34, 252.0, math.pi / 2)
        start_view = (table.cx, table.cy, table.radius, table.ELEV)
        lines = [
            ("Mixed with", _load_font(26 if wide else 30), (168, 176, 192), 0),
            ("Soundpad Studio", _load_font(66 if wide else 72, bold=True), (250, 251, 255), 44),
            ("soundpad-studio.github.io", _load_font(30 if wide else 34, bold=True), (6, 20, 14), 168),
            ("Free and open source for macOS, Windows and Linux", _load_font(20 if wide else 22), (168, 176, 192), 256),
        ]
        text_y = height * 0.5 - 140 if wide else height * 0.575
        turn_frames = 1.5 * fps
        deg0 = disc_degs[last_i] % 360.0
        for oi in range(outro_frames):
            if cancel_event is not None and cancel_event.is_set():
                proc.kill()
                raise RuntimeError("Video export cancelled")
            p = min(1.0, (oi + 1) / turn_frames)
            move = _smoothstep(p)
            canvas = outro_bg.copy()
            if last_main_rgb is not None and oi < 0.6 * fps:
                canvas = Image.blend(last_main_rgb, canvas, _smoothstep((oi + 1) / (0.6 * fps)))
            glow_px = int(end_view[2] * 4.2 * (0.4 + 0.6 * move))
            halo = table.glow.resize((glow_px, glow_px)).point(lambda v, k=0.34 * move: int(v * k))
            view = tuple(a + (b - a) * move for a, b in zip(start_view, end_view))
            canvas.paste(Image.new("RGB", halo.size, (34, 211, 138)), (int(view[0] - glow_px / 2), int(view[1] - glow_px / 2)), halo)
            # Yavaşlayarak tam dik konumda durur
            deg = 360.0 - (360.0 - deg0) * (1.0 - p) ** 2
            face = Image.blend(discs[last_i], logo_disc, _smoothstep((p - 0.15) / 0.5))
            table.draw_disc(canvas, face, deg, view=view, light_deg=-70.0 * _smoothstep((oi - 0.5 * fps) / (2.4 * fps)))

            odraw = ImageDraw.Draw(canvas, "RGBA")
            for li, (txt, font, col, dy) in enumerate(lines):
                show = _smoothstep((oi - (0.95 + 0.14 * li) * fps) / (0.45 * fps))
                if show <= 0.0:
                    continue
                tw = odraw.textlength(txt, font=font)
                tx = width * 0.48 if wide else center_x - tw / 2
                ty = text_y + dy + (1.0 - show) * 22
                if li == 2:  # adres: yeşil tuş
                    px0 = tx if wide else tx - 26
                    odraw.rounded_rectangle([px0, ty - 14, px0 + tw + 52, ty + font.size + 18], radius=14, fill=(34, 211, 138, int(255 * show)))
                    tx = px0 + 26
                odraw.text((tx, ty), txt, font=font, fill=(*col, int(255 * show)))
            proc.stdin.write(canvas.tobytes())
        if progress_cb:
            progress_cb(0.95, "Outro & MP4 paketleniyor...")

        proc.stdin.close()
        stderr_bytes = proc.stderr.read() if proc.stderr else b""
        ret = proc.wait(timeout=60)
        if ret != 0 or not os.path.exists(tmp_out):
            raise RuntimeError(f"FFmpeg encode failed ({ret}): {stderr_bytes.decode('utf-8', errors='replace')[:220]}")

        os.replace(tmp_out, output_path)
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


if __name__ == "__main__":
    # Motor bu dosyayı ayrı süreçte çalıştırır: bilgiler stdin'den JSON, ilerleme stdout'a "@[oran, mesaj]"
    if hasattr(os, "nice"):
        os.nice(10)
    render_mix_video(
        audio_path=sys.argv[1], output_path=sys.argv[2], meta=json.load(sys.stdin), aspect=sys.argv[3], ffmpeg_bin=sys.argv[4],
        progress_cb=lambda pct, msg: print("@" + json.dumps([pct, msg]), flush=True),
    )
