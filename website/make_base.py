"""Ortak üst menü ve alt bölümü bütün sayfalara basar: python3 website/make_base.py

Menü burada değişir, sayfalardaki `base:` işaretleri arası elle düzenlenmez.
"""
import glob
import html
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
GITHUB = "https://github.com/Soundpad-Studio/soundpad-studio"
# (EN yolu, TR yolu, EN ad, TR ad, EN açıklama, TR açıklama)
FEATURES = [
    ("dj-mixer", "tr/dj-mikser", "DJ mixer", "DJ mikser", "Two decks, private cue, automatic mixes", "İki deck, gizli ön dinleme, otomatik miks"),
    ("mic-effects", "tr/mikrofon-efektleri", "Mic effects", "Mikrofon efektleri", "Auto-Tune and 20 more, with before/after demos", "Auto-Tune ve 20 efekt daha, önce/sonra dinle"),
    ("music-effects", "tr/muzik-efektleri", "Music effects", "Müzik efektleri", "Slowed, 8D, nightcore on any song", "Her şarkıya slowed, 8D, nightcore"),
    ("streaming", "tr/yayinci-kurulumu", "Streaming", "Yayıncılık", "Discord, OBS overlay and chat triggers", "Discord, OBS overlay ve sohbetten tetikleme"),
    ("recording-video", "tr/kayit-ve-video", "Recording & video", "Kayıt ve video", "WAV, MP3 and a spinning vinyl video", "WAV, MP3 ve dönen plak videosu"),
]
GUIDES = [
    ("docs/guide-macos", "docs/guide-macos", "Install on macOS", "macOS kurulumu", "macOS 14 or newer", "macOS 14 ve üstü, İngilizce"),
    ("docs/guide-windows", "docs/guide-windows", "Install on Windows", "Windows kurulumu", "Windows 10 and 11", "Windows 10 ve 11, İngilizce"),
    ("docs/guide-linux", "docs/guide-linux", "Install on Linux", "Linux kurulumu", "PipeWire or PulseAudio", "PipeWire ya da PulseAudio, İngilizce"),
    ("docs/user-guide", "docs/user-guide-tr", "User guide", "Kullanım kılavuzu", "Every tab and button explained", "Her sekme ve düğme anlatılıyor"),
    ("docs/changelog", "docs/changelog", "Changelog", "Yama notları", "What changed in each version", "Her sürümde ne değişti"),
]
HELP = ("troubleshooting", "tr/sorun-giderme", "Troubleshooting", "Sorun giderme")
FOOT = [
    ("docs/user-guide", "docs/user-guide-tr", "User guide", "Kılavuz"), HELP, ("docs/changelog", "docs/changelog", "Changelog", "Yama notları"),
    ("docs/roadmap", "docs/roadmap", "Roadmap", "Yol haritası"), ("docs/support", "docs/support", "Support", "Destek"),
    ("docs/security", "docs/security", "Security", "Güvenlik"), ("docs/license", "docs/license", "License", "Lisans"),
    ("docs/third-party-notices", "docs/third-party-notices", "Third-party notices", "Üçüncü taraf bildirimleri"),
    ("docs/contributing", "docs/contributing", "Contributing", "Katkı"), ("docs/code-of-conduct", "docs/code-of-conduct", "Code of conduct", "Davranış kuralları"),
]
PAIRS = {p[0]: p[1] for p in FEATURES + GUIDES + [HELP] if p[0] != p[1]}


# Sayfa geçişi ve açılış perdesi (styles.css: .wipe). Betik, ilk boyamadan önce çalışsın diye satır içi.
WIPE = '''<div class="wipe" aria-hidden="true"><i></i><b><svg class="w-mark" viewBox="0 0 200 200"><circle class="w-ring" cx="100" cy="100" r="94" pathLength="1"/><g class="w-pad"><rect x="44" y="44" width="52" height="52" rx="11"/><path class="w-bars" d="M62 62v16M70 56v28M78 62v16"/></g><g class="w-pad w-play"><rect x="104" y="44" width="52" height="52" rx="11"/><path d="M124 60l14 10-14 10z"/></g><g class="w-pad"><rect x="44" y="104" width="52" height="52" rx="11"/><circle class="w-rec" cx="70" cy="130" r="5"/></g><g class="w-pad"><rect x="104" y="104" width="52" height="52" rx="11"/><g class="w-disc"><circle cx="130" cy="130" r="10"/><path d="M130 123v-3"/></g></g></svg><span>Soundpad Studio</span></b></div>
  <script>try { const h = document.documentElement, s = sessionStorage; if (s.sp_wipe) h.classList.add('wipe-in'); else if (!s.sp_seen && document.body.dataset.bg === 'home') h.classList.add('boot'); s.sp_seen = 1; s.removeItem('sp_wipe'); } catch (_) { /* depolama kapalı: perde oynamaz */ }</script>'''


def base(page):
    """page: uzantısız yol ("index", "tr/dj-mikser"). (üst, alt) HTML döner."""
    home = page == "index"
    tr = page in PAIRS.values()
    up = "../" * page.count("/")
    root = up or "./"

    def text(en, turkish):
        if home:  # ana sayfa dili tarayıcıda değişir (app.js)
            return f'<span data-tr="{html.escape(turkish)}">{html.escape(en)}</span>'
        return html.escape(turkish if tr else en)

    def attrs(en, turkish):
        here = ' aria-current="page"' if page in (en, turkish) else ""
        both = f' data-tr-href="{turkish}"' if home and en != turkish else ""
        return f'href="{up}{turkish if tr else en}"{both}{here}'

    def drop(en, turkish, items):
        links = "".join(f'<a {attrs(p[0], p[1])}><b>{text(p[2], p[3])}</b><span>{text(p[4], p[5])}</span></a>' for p in items)
        here = ' class="here"' if any(page in p[:2] for p in items) else ""
        return f'<details name="top"><summary{here}>{text(en, turkish)}</summary><div class="drop">{links}</div></details>'

    other = {**PAIRS, **{v: k for k, v in PAIRS.items()}}.get(page)
    if home:
        lang = '<button class="pill-btn" id="langBtn" type="button" onclick="toggleLang()" lang="tr">Türkçe</button>'
    elif other:
        lang = f'<a class="pill-btn" href="{up}{other}" hreflang="{"en" if tr else "tr"}" lang="{"en" if tr else "tr"}">{"English" if tr else "Türkçe"}</a>'
    else:
        lang = ""
    # ana sayfada aynı sayfanın kurulum bölümüne iner
    install = "#installPanel" if home else f"{root}#installPanel"
    head = f'''{WIPE}
  <canvas id="webglBg" aria-hidden="true"></canvas>
  <div class="noise"></div>
  <a class="skip" href="#main">{text("Skip to content", "İçeriğe geç")}</a>
  <header class="top">
    <div class="container top-bar">
      <a class="brand" href="{root}"><img src="{up}assets/soundpad_logo.png" width="32" height="32" alt="" /><span>SOUNDPAD STUDIO</span></a>
      <nav class="top-nav" id="topNav" aria-label="{"Ana menü" if tr else "Main"}">
        {drop("Features", "Özellikler", FEATURES)}
        {drop("Guides", "Kılavuzlar", GUIDES)}
        <a {attrs(*HELP[:2])}>{text(*HELP[2:])}</a>
        <a href="{GITHUB}" target="_blank" rel="noopener">GitHub</a>
      </nav>
      <div class="nav-actions">
        {lang}
        <a class="pill-btn go" href="{install}">{text("Download", "İndir")}</a>
        <button class="menu-btn" type="button" aria-expanded="false" aria-controls="topNav" aria-label="{"Menü" if tr else "Menu"}"><i></i><i></i></button>
      </div>
    </div>
  </header>'''
    links = "\n      ".join(f'<a {attrs(p[0], p[1])}>{text(p[2], p[3])}</a>' for p in FEATURES + FOOT)
    foot = f'''<footer class="footer">
    <div class="container">
      <div class="foot-links">
      {links}
      <a href="{GITHUB}" target="_blank" rel="noopener">GitHub</a>
      <a href="https://sheekbot.com" target="_blank" rel="noopener">SheekBot</a>
      </div>
      <span>SOUNDPAD STUDIO • GNU GPL-3.0 • BYK1LLA</span>
    </div>
  </footer>
  <script src="{up}site.js"></script>'''
    return head, foot


def stamp(source, page):
    for name, block in zip(("head", "foot"), base(page)):
        source, n = re.subn(rf"<!-- base:{name} -->.*?<!-- /base:{name} -->",
                            lambda _: f"<!-- base:{name} -->\n  {block}\n  <!-- /base:{name} -->", source, flags=re.S)
        if n != 1:
            raise ValueError(f"{page}: base:{name} işareti {n} kez var, 1 olmalı")
    return source


def pages():
    for path in sorted(glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)):
        yield path, os.path.relpath(path, ROOT)[:-5].replace(os.sep, "/")


if __name__ == "__main__":
    for path, page in pages():
        with open(path, encoding="utf-8") as f:
            source = f.read()
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(stamp(source, page))
        print(page)
