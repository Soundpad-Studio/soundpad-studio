import os
import subprocess
import sys
from PIL import Image, ImageDraw

iconset = os.path.expanduser("~/soundpad/AppIcon.iconset")
os.makedirs(iconset, exist_ok=True)

def render_icon(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = int(size * 0.08)
    radius = int(size * 0.225)
    # macOS koyu mat grafit zemin + ince çerçeve
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        fill=(18, 22, 30, 255),
        outline=(44, 54, 72, 255),
        width=max(1, size // 128),
    )

    # Ortada sadece 5 adet keskin minimal ses barı (Apple Voice Memos / Studio tarzı)
    heights = [0.24, 0.44, 0.62, 0.40, 0.22]
    bar_w = max(2, int(size * 0.068))
    gap = max(2, int(size * 0.048))
    total_w = len(heights) * bar_w + (len(heights) - 1) * gap
    start_x = (size - total_w) // 2
    cy = size // 2

    for i, h_ratio in enumerate(heights):
        bh = int(size * h_ratio)
        x0 = start_x + i * (bar_w + gap)
        y0 = cy - bh // 2
        x1 = x0 + bar_w
        y1 = cy + bh // 2
        color = (34, 197, 94, 255) if i != 2 else (74, 222, 128, 255)
        draw.rounded_rectangle([x0, y0, x1, y1], radius=bar_w // 2, fill=color)

    return img

for s in [16, 32, 128, 256, 512]:
    render_icon(s).save(f"{iconset}/icon_{s}x{s}.png")
    render_icon(s * 2).save(f"{iconset}/icon_{s}x{s}@2x.png")

app = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Applications/byk1lla Soundpad Studio.app")
icns_out = os.path.join(app, "Contents/Resources/AppIcon.icns")
os.makedirs(os.path.dirname(icns_out), exist_ok=True)
subprocess.run(["iconutil", "-c", "icns", iconset, "-o", icns_out], check=True)
print("Minimal vektör ikon oluşturuldu:", icns_out)
