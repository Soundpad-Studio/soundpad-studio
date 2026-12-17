# Soundpad Studio — Detaylı Kullanım Rehberi (Türkçe)

> **Dil:** [English Guide (USER_GUIDE.md)](USER_GUIDE.md) | **Türkçe**

**Soundpad Studio v1.7.2** için tek tıkla kurulumdan Auto-Mix'e, MP3/WAV mix kaydetmeden 21 canlı mikrofon efektine kadar her şeyin adım adım görsel rehberi!

---

## 1. Tek Tıkla Tak-Çalıştır Kurulum

### macOS 14+ (Native SwiftUI Uygulaması)
```bash
git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x install_macos.sh
./install_macos.sh
```
`install_macos.sh` Homebrew, Python 3, FFmpeg ve BlackHole 2ch'yi otomatik kurar, `.venv` oluşturur, `byk1lla Soundpad Studio.app` uygulamasını derleyip otomatik açar.

### Zip dosyasını mı indirdin?

1. Arşivin tamamını kalıcı bir klasöre aç. Uygulama ve ses motoru aynı klasörde, birbirlerine ihtiyaçları var.
2. O klasörde Terminal'i açıp `bash install_macos.sh` çalıştır. Python paketlerini kurar ve uygulamayı senin Mac'inde derler, bu yüzden macOS uyarı göstermez.

Zip'teki uygulamayı doğrudan açarsan macOS engeller, çünkü uygulama Apple onaylı değil:

1. Uyarıda **Bitti**'ye bas. Uygulamayı Çöp Sepeti'ne taşıma.
2. **Sistem Ayarları > Gizlilik ve Güvenlik**'i aç, **Güvenlik** bölümüne in.
3. Uygulama adının yanındaki **Yine de Aç**'a bas ve parolanla onayla.

Uygulama motoru önce kendi yanında, sonra kurulduğu klasörde, sonra `~/soundpad` içinde arar. Hiçbirinde yoksa ne yapman gerektiğini penceresinde yazar.

### Windows 10/11
1. Repoyu indirin ve **`install_windows.bat`** dosyasına çift tıklayın (Python 3.12 + FFmpeg + bağımlılıklar otomatik kurulur).
2. Discord / Roblox / OBS'e ses göndermek için [VB-Audio Virtual Cable](https://vb-audio.com/Cable/) kurup uygulama içinden **Otomatik Diz** butonuna basın.

### Linux (PipeWire / PulseAudio)
```bash
git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad
cd ~/soundpad
chmod +x install_linux.sh
./install_linux.sh
```

---

## 2. Ana Stüdyo Arayüzü

![Soundpad Studio Türkçe Ana Arayüz](screenshots/tr/main-studio.png)

### Ses Akış Mimarisi
```mermaid
flowchart LR
    A["Deck A (Şarkı + 14 Müzik FX)"] --> CF["Crossfader / Auto-Mix"]
    B["Deck B (Mashup + Vokal/Beat EQ)"] --> CF
    MIC["Mikrofon + 21 Pedalboard FX"] --> MIX["44.1 kHz Çift Hatlı Mikser"]
    PAD["Soundpad Klipleri + Kısayollar"] --> MIX
    CF --> MIX
    MIX -->|"Kulaklık (OUT / CUE)"| EAR["Sadece Senin Kulağın (Ön Dinleme)"]
    MIX -->|"Sanal Kablo (SEND / ON AIR)"| DC["Discord / OBS / Roblox / Oyunlar"]
    MIX -->|"Arka Plan Thread"| REC["Mix Kaydedici (MP3 320k / WAV)"]
```

---

## 3. Normal Çalma vs. DJ Mix Modu

Müzik panelinin **en üst solunda** iki mod arasında tek tıkla geçebilirsin:
- **♪ Normal Çalma:** Sade, temiz tek oynatıcı.
- **🎛 DJ Mix Modu:** Yan yana **Deck A | Deck B** çift DJ masasına dönüşür:
  - **Sürükle-Bırak:** Arama, Beğenilenler veya Playlistlerden herhangi bir şarkıyı tutup **Deck A** veya **Deck B** dikdörtgenine bırak.
  - **Sadece Bana (CUE) vs. ON AIR (Mic):** Deck A Discord'da canlı çalarken, Deck B'yi **Sadece Bana (CUE)** modunda kulaklığında dinleyip hazırla; tam zamanı gelince **ON AIR** açıp yayına ver!
  - **Tek Tıkla Yumuşak Geçiş:** Sürüklemekle uğraşmadan **`◄ A (3s)`**, **`50/50`** veya **`B ► (3s)`** butonlarıyla 3 saniyede pürüzsüz geçiş yap.
  - **CUE Noktası & Dakika Atlama:** `-10s / -5s / +5s / +10s`, `mm:ss` tam saniye girişi ve **`CUE` / `▶ CUE`** ile anında drop noktasına dön.

---

## 4. Auto-Mix (Playlist Mixleme)

1. **Beğenilenler** veya herhangi bir **Spotify Playlist**'ini aç.
2. *Baştan Çal* yanındaki **`🎛 Playlisti Mixle`** butonuna bas.
3. Auto-DJ otomatik olarak:
   - **DJ Mix Modu**'nu açar ve ilk şarkıyı **Deck A**'da başlatır.
   - Sıradaki şarkıyı bitişten yaklaşık 45 saniye önce **Deck B**'de hazırlar, 10 saniye kala (veya sen **`⏭ Şimdi Geç`** dediğinde) geçişi başlatır.
   - İki şarkının **BPM'ini tahmin edip gösterir**; tempoyu ya da tonu eşitlemez. Çalan şarkının son saniyelerinde, en fazla 7 saniyelik yumuşak bir geçiş yapar.

---

## 5. Canlı Mix Kaydetme & Animasyonlu DJ Mix Video Çıktısı (`9:16` & `16:9`)

**DJ Mix Modu**'nda crossfader'ın hemen altında:
1. **`MP3`** veya **`WAV`** seç; istersen **`+ Mik`** işaretleyip mikrofon efektlerini de kayda dahil et.
2. **`● MİXİ KAYDET`** ile kaydı başlat, **`■ DURDUR`** ile bitir. Baştaki dijital sessizlik otomatik kırpılır. Klasörde yalnızca ses ve video dosyaların durur, geçiş zamanlaması gizli bir alt klasörde saklanır.
3. **`9:16`** (Reels / TikTok / Shorts) veya **`16:9`** (YouTube / Discord) seçip **`🎬 Video Al`** butonuna bas:
   - **3D Yazı-Tura Kapak Geçişi:** Crossfader Deck A'dan Deck B'ye geçerken albüm kapağı dönen vinil plakla birlikte 180° döner ve bas vuruşuna göre nefes alır.
   - **48 Bant FFT Spektrum:** Gerçek sesten üretilen canlı ekolayzır ve geçiş noktası işaretli cam HUD paneli.
4. Hazır olunca yeşil **`▶`** butonuyla MP4 videoyu direkt aç, ya da **`📁 Klasör`** ile `~/Music/SoundpadStudio_Mixes/` klasörüne git.
5. **Tek şarkıyı efektleriyle** dışa aktarmak için şarkıyı çal, efektleri seç ve **Canlı Şarkı FX** bölümünde **`WAV`**, **`MP3`**, **`9:16`** ya da **`16:9`** düğmesine bas. Şarkının tamamı arka planda işlenir. Dosyada pitch hızı da değiştirir: slowed yavaşlar, nightcore hızlanır.

---

## 6. Streamer Elements: Canlı OBS / SIGIL Overlay & SheekBot

Üst bardan **`📺 Streamer Elements`** sekmesine geç:
- **Canlı Yayın Overlay (`http://127.0.0.1:18492/overlay`):**
  - **OBS Studio** veya **SIGIL**'e **Browser Source** (`600 × 170`, `60 FPS`, şeffaf arka plan) olarak ekle.
  - Dönen vinil plak, beat'e göre zıplayan albüm kapağı, Deck A → B arası canlı 3D yazı-tura dönüşü ve ses spektrumu gösterir.
  - Tarayıcıda önizlemek için `?bg=dark&always=1` parametresini kullanabilirsin.
- **SheekBot Canlı Yayın Entegrasyonu (Twitch / Kick / YouTube):**
  - **Ayarlar → Entegrasyonlar** kısmından dinleme yetkili SheekBot **app token (`sbk_...`)** girip **Kaydet & Doğrula**'ya bas.
  - **Sesleri İndir** ile SheekBot'un 72 hazır sesini yereline indir; izleyiciler port açmadan `!pad <ses>` ve `!fx <efekt>` tetikleyebilsin.

---

## 6. Ayarlar, Spotify API & Canlı Motor Logları

![Soundpad Studio Türkçe Ayarlar](screenshots/tr/settings-modal.png)

- Spotify Beğenilenler ve Playlistlerin için **Client ID / Client Secret** bilgilerini buradan güvenle girebilirsin (yalnızca yerel `config.json` dosyasında `0600` izinle saklanır).
- Ses cihazı değiştirdiğinde **Ses Akışlarını Sıfırla** veya **Otomatik Diz** butonlarını kullanabilirsin.

---

## 7. Video Rehberler (Yakında)

> *Video tanıtım ve eğitim klipleri çekildikten sonra doğrudan buraya ve GitHub Releases'a eklenecektir.*
>
> **Planlanan Video Serisi:**
> 1. *60 Saniyede Tak-Çalıştır Kurulum & Discord/Roblox Ses Yönlendirme*
> 2. *DJ Mix Modu: CUE Ön Dinleme, ON AIR Drop ve Auto-Mix*
> 3. *21 Mikrofon Efekti & 14 Şarkı Efekti Canlı Demo*
