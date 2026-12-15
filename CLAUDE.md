# Soundpad Studio

Yerel çalışan ses stüdyosu: soundpad, mikrofon/müzik efektleri, çift deck DJ mikser, OBS overlay, mix videosu. GPL-3.0.

## Mimari

| Parça | Yer | Not |
|---|---|---|
| Ses motoru | `engine_server.py` | Tek dosya, bilerek bölünmedi. Mikser thread'i + `127.0.0.1:18492` HTTP API |
| Video dışa aktarma | `mix_video_exporter.py` | Pillow + ffmpeg. Motor bunu yalnızca export anında import eder |
| Web arayüzü | `web/index.html`, `web/overlay.html` | Build yok. `/` ve `/overlay` olarak sunulur |
| macOS uygulaması | `SwiftApp/SoundpadStudio.swift` | Motoru `~/soundpad` klasöründen başlatır (yol sabit) |
| Win/Linux penceresi | `launcher.py` | Motoru açar, web arayüzünü pencerede gösterir |
| Paket kurulumu | `ensure_deps.py` | `requirements.txt` değiştiyse açılışta `.venv`'e kurar. Hash `.venv/.requirements.sha256` içinde. Yalnız stdlib |
| Tanıtım sitesi | `website/` | Canlısı ayrı repo: `Soundpad-Studio/soundpad-studio.github.io`. Buradaki değişiklik oraya elle kopyalanır. Üst menü ve alt bölüm `make_base.py` içinde; değişince `python3 website/make_base.py` bütün sayfalara basar |

Arayüzler motoru 0,5 sn'de bir `GET /state` ile okur, `POST /<komut>` ile yönetir. POST için `X-Studio-Token` başlığı (`~/.byk1lla_api_token`) ya da web arayüzünün `sp_session` çerezi gerekir.

## Komutlar

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pyflakes   # ayrıca ffmpeg gerekir
.venv/bin/python engine_server.py                      # motor + web arayüzü
.venv/bin/python -m unittest discover -s tests         # testler (web arayüzü testleri için node gerekir)
.venv/bin/pyflakes engine_server.py launcher.py ensure_deps.py mix_video_exporter.py make_icon.py tests
swiftc -O -framework MediaPlayer SwiftApp/SoundpadStudio.swift -o build/SoundpadStudio
python3 -m http.server 8080 -d website                 # site önizleme
```

## Kurallar

- **Hatayı sessizce yutma.** `except: pass` yazma, en azından `log_engine(...)` ile logla.
- **Dış veriyi escape etmeden HTML'e basma.** Parça/playlist/klip adı, kapak URL'i, cihaz adı: `esc()`. Inline `onclick` içine veri gömme; `data-index` + event delegation kullan.
- **Yeni bağımlılık** `requirements.txt` ve `THIRD_PARTY_NOTICES.md` dosyalarına eklenir.
- **Sürüm** `engine_server.py` içindeki `APP_VERSION`'dan gelir. Diğer dosyalardaki kopyalar ona uymalı; `test_version_is_consistent` uymayanı yakalar.
- Uygulama adı, bundle ID ve `~/.byk1lla_*` dosya adlarındaki `byk1lla` değişmez: kullanıcı verisi bunlara bağlı.
- Sitede ölçülmemiş gecikme/performans rakamı ya da var olmayan dosyaya link verme.
- Arayüz ve site metinleri EN + TR birlikte güncellenir. `CHANGELOG.md` de öyle.
- Push, tag, release ve site deploy yalnızca açıkça istendiğinde.
