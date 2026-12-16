# byk1lla Soundpad Studio (Türkçe Rehber)

> **[English README](README.md)** | **Türkçe README**

**Gerçek zamanlı Soundpad, Canlı Mikrofon Ses Değiştirici (14 Efekt), Canlı Şarkı FX (Pitch / Slowed+Reverb / 8D / Bass Boost) ve Spotify / YouTube Discord Ses Mikseri**

---

## Ekran Görüntüleri

### Ana Stüdyo (Müzik Çalar, Canlı Şarkı FX, 5 Kanallı Mikser, Canlı Mikrofon FX)
![byk1lla Soundpad Studio Ana Pencere](docs/screenshots/tr/main-studio.png)

### Stüdyo ve Ses Motoru Ayarları
![byk1lla Soundpad Studio Ayarlar](docs/screenshots/tr/settings-modal.png)

---

## Öne Çıkan Özellikler

- **Çift Hatlı Gerçek Zamanlı Ses Mikseri (`44.1 kHz`):** **Kulaklık Müziği**, **Discord Müziği**, **Mikrofon**, **Soundpad Klipleri** ve **Sanal Giriş (`BH_IN`)** kanallarını birbirinden bağımsız kontrol et; canlı seviye göstergeleri ve patlama önleyici çıkış limitleyicisi (Anti-Clip Limiter) ile temiz ses al.
- **Dahili Müzik İstemcisi (Spotify + YouTube + SoundCloud):**
  - Şarkı ara, **Spotify Beğenilen Şarkılar** ve **Playlistlerim** listelerini aç (100+ parçalık listelerde tam sayfalama), veya harici Spotify uygulamasını canlı takip et (`live_follow`).
  - YouTube (`yt-dlp`) akışında kısıtlama olursa otomatik SoundCloud (`scsearch1:`) yedeğine geçer.
  - **Apple Medya Tuşları (F7/F8/F9)**, AirPods dokunmatik kontrolleri ve **macOS Kontrol Merkezi Now Playing** tam uyumlu.
- **Canlı Şarkı FX (`LiveMusicDSP`):**
  - **8 Hazır Preset:** `Temiz`, `Slowed + Reverb`, `Nightcore`, `Bass Boost`, `Su Altı`, `8D Audio`, `Lo-Fi Radyo`, `Konser Salonu`
  - **5 Canlı Slider:** Şarkı Tonu / Pitch (`-12..+12 st`), Reverb, Bass Güçlendir, Su Altı Filtresi (LPF), 8D Çevresel Panning.
- **Canlı Mikrofon FX (`LiveMicDSP` — Spotify Pedalboard DSP):**
  - **14 Hazır Preset:** `Temiz`, `Stüdyo Reverb`, `Hamam Yankısı`, `Polis Telsizi`, `Megafon`, `Tost Makinesi`, `Robot`, `Uzaylı`, `Kalın Ses`, `Şeytan`, `Sincap`, `Helyum`, `Mağara`, `Stadyum`
  - **7 Canlı Slider:** Reverb, Ses Tonu (Pitch), Telsiz/Drive, Eko/Gecikme, Chorus, Robot Mod, Bitcrush + **Mikrofon Gürültü Kapısı (Noise Gate)** ve **Kendini Dinle (Monitor)**.
- **Soundpad Paneli:**
  - `.mp3`, `.wav`, `.ogg`, `.flac`, `.m4a` ve video dosyalarını (`.mp4`, `.mov`, `.mkv`, `.webm` otomatik MP3'e çevrilir) tek tıkla ekle.
  - **Özel Klip İsmi (Kalem ikonu `✎`):** Dosya adını bozmadan istediğin ismi ver.
  - **Tek Tıkla Kısayol Tuşu (`Tuş Ata` → Klavyeden tuşa bas):** Karmaşık kutular yok, tek tuşla ata veya sil (`Backspace`), `Esc` ile anında her şeyi sustur.
  - Klip başına **Loop**, **Üst Üste Çal (Overlap)** ve genel **Pitch (`0.7x–1.4x`)**.
- **Çift Dil Desteği (`EN | TR`):** Üst bardan anında İngilizce / Türkçe geçiş.

---

## Kurulum Rehberleri (macOS / Windows / Linux)

### macOS (Tam Native SwiftUI Uygulaması + Ses Motoru)

```bash
# 1. Gerekli araçları kur
xcode-select --install
brew install python ffmpeg blackhole-2ch
sudo killall coreaudiod

# 2. Projeyi indir ve tek komutla derle
git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x build.sh
./build.sh

# 3. Uygulamayı aç
open ~/Applications/"byk1lla Soundpad Studio.app"
```

**Discord Ayarları (macOS):**
1. **Audio MIDI Setup** uygulamasından Kulaklık, Mikrofon ve `BlackHole 2ch` cihazlarının hepsini **44.100 Hz** yap.
2. Uygulama içinde:
   - **Kulaklık Çıkışı (OUT):** Kendi kulaklığın
   - **Discord (SEND):** `BlackHole 2ch`
   - **Mikrofon (MIC):** Gerçek mikrofonun
   - **Yayın (SEND):** Açık
3. **Discord → Ayarlar → Ses ve Görüntü:**
   - **Giriş Aygıtı:** `BlackHole 2ch`
   - **Çıkış Aygıtı:** Kendi kulaklığın
   - Müzik ve ses efektlerinin boğulmaması için **Gürültü Azaltma (Krisp)** ve **Yankı Engelleme** seçeneklerini kapatman önerilir.

> **Hazır zip indirdiysen:** macOS uygulamayı ilk açılışta engeller. **Sistem Ayarları > Gizlilik ve Güvenlik > Yine de Aç** ile izin ver ([adım adım](docs/USER_GUIDE.tr.md#zip-dosyasını-mı-indirdin)).

Detaylı İngilizce rehber: [docs/GUIDE_MACOS.md](docs/GUIDE_MACOS.md)

---

### Windows 10 / 11 (Tam Stüdyo Arayüzü + VB-Audio Virtual Cable)

> **Tam Masaüstü Arayüzü:** `start_windows.bat` dosyasını çift tıklaman yeterli! Python ortamını otomatik kurar, ses motorunu başlatır ve Chrome/Edge uygulama penceresi modunda (`http://127.0.0.1:18492`) tam stüdyo arayüzünü açar.

1. [Python 3.10+](https://www.python.org/downloads/) ("Add Python to PATH" işaretli) ve FFmpeg (`winget install Gyan.FFmpeg`) kur.
2. [VB-Audio Virtual Cable](https://vb-audio.com/Cable/) indirip `VBCABLE_Setup_x64.exe`'yi Yönetici olarak kur ve bilgisayarı yeniden başlat.
3. Projeyi indir ve **`start_windows.bat`** dosyasını çalıştır:
   ```powershell
   git clone https://github.com/Soundpad-Studio/soundpad-studio.git $HOME\soundpad
   cd $HOME\soundpad
   .\start_windows.bat
   ```
4. Açılan arayüzde **Ses Yönlendirme** bölümünden `Discord (SEND)` olarak `CABLE Input`, **Discord → Giriş Aygıtı** olarak `CABLE Output` seç.

Detaylı Windows rehberi: [docs/GUIDE_WINDOWS.md](docs/GUIDE_WINDOWS.md)

---

### Linux (Tam Stüdyo Arayüzü + PipeWire / PulseAudio)

1. Sistem paketlerini kur (Ubuntu/Debian örneği):
   ```bash
   sudo apt update
   sudo apt install -y python3 python3-venv ffmpeg libportaudio2 libsndfile1 pulseaudio-utils
   ```
2. Sanal Discord mikrofon hattını oluştur:
   ```bash
   pactl load-module module-null-sink sink_name=soundpad_send sink_properties=device.description="Soundpad_SEND" rate=44100 channels=2
   ```
3. Projeyi indir ve **`start_linux.sh`** ile tam stüdyo arayüzünü başlat:
   ```bash
   git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
   cd ~/soundpad
   chmod +x start_linux.sh
   ./start_linux.sh
   ```
4. **Discord → Giriş Aygıtı** olarak **`Monitor of Soundpad_SEND`** seç.

Detaylı Linux rehberi (Arch/Fedora dahil): [docs/GUIDE_LINUX.md](docs/GUIDE_LINUX.md)

---

## Spotify Bağlantısı (Opsiyonel)

Spotify olmadan da YouTube/SoundCloud üzerinden arama yapıp çalabilirsin. Kendi Spotify listelerini ve beğenilenlerini görmek için:
1. [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) üzerinden yeni uygulama oluştur.
2. Redirect URI olarak `http://127.0.0.1:8888/callback` ekle.
3. `Client ID` ve `Client Secret` bilgilerini `~/soundpad/config.json` dosyasına yapıştır ve uygulamadaki **Ayarlar (`⚙`) → Motoru Yeniden Başlat** butonuna bas.

---

## Yama Notları ve Geri Bildirim

- **Yama Notları (TR / EN):** [CHANGELOG.md](CHANGELOG.md)
- **Hata Bildir (Bug Report):** [GitHub Hata Bildirimi Aç](https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=bug_report.md)
- **Öneri / Geri Bildirim:** [Özellik Öner](https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=feature_request.md)

---

## Lisans

[GNU General Public License v3.0 (GPL-3.0)](LICENSE) ile açık kaynak olarak yayınlanmıştır. Türetilmiş dağıtımların da GPL-3.0 şartlarına uyması gerekir.
