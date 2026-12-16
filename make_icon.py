"""assets/soundpad_logo.png'den uygulama ikonunu (AppIcon.icns) üretir: python3 make_icon.py [uygulama yolu]"""
import os
import subprocess
import sys
import tempfile

from PIL import Image

LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "soundpad_logo.png")


def render_icon(size):
    logo = Image.open(LOGO).convert("RGBA")
    logo = logo.crop(logo.getchannel("A").getbbox())
    body = round(size * 824 / 1024)  # Apple ızgarası: 1024'te 824'lük gövde, her yanda 100 boşluk
    if size <= 32:  # küçük boyda koyu tuşlar zeminde kayboluyor: tuşlara yaklaş ve aydınlat
        edge, alpha = logo.width // 10, logo.getchannel("A")
        logo = logo.crop((edge, edge, logo.width - edge, logo.height - edge)).resize(logo.size, Image.LANCZOS)
        logo = logo.point([round(255 * (v / 255) ** 0.62) for v in range(256)] * 3 + list(range(256)))
        logo.putalpha(alpha)
    icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    icon.alpha_composite(logo.resize((body, body), Image.LANCZOS), ((size - body) // 2, (size - body) // 2))
    return icon


if __name__ == "__main__":
    app = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Applications/byk1lla Soundpad Studio.app")
    icns_out = os.path.join(app, "Contents", "Resources", "AppIcon.icns")
    os.makedirs(os.path.dirname(icns_out), exist_ok=True)
    with tempfile.TemporaryDirectory(suffix=".iconset") as iconset:
        for s in (16, 32, 128, 256, 512):
            render_icon(s).save(f"{iconset}/icon_{s}x{s}.png")
            render_icon(s * 2).save(f"{iconset}/icon_{s}x{s}@2x.png")
        subprocess.run(["iconutil", "-c", "icns", iconset, "-o", icns_out], check=True)
    print("Uygulama ikonu oluşturuldu:", icns_out)
