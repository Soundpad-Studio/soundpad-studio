# Changelog / Yama Notları — Soundpad Studio

---

## Yayınlanmadı / Unreleased

### English
- **Voice cutting out on Discord and in games:** The virtual cable (BlackHole) takes and gives sound in bursts of up to ~90 ms, longer than the buffer the engine kept for it, so friends heard short gaps in your voice. The buffer now grows by one block after each gap, up to ~185 ms, and stays small on devices that do not need it.
- **Auto-Tune sounds cleaner:** The voice is no longer sped up and pushed back by whole periods; it is cut into small pieces locked to your voice's own pulses and laid at the note's pitch. No more crackle at the jumps, and vibrato stays on the note. Notes are now chromatic: every half step, so the song's key no longer matters. A note changes only when you sing clearly closer to the next one. The mic delay grows by ~13 ms with Auto-Tune on.

### Türkçe
- **Discord'da ve oyunda ses kesilmesi:** Sanal kablo (BlackHole) sesi ~90 ms'ye varan yığınlarla alıp veriyor; motorun ona ayırdığı tampon bundan kısaydı, arkadaşların sesinde kısa boşluklar duyuyordu. Tampon artık her boşluktan sonra bir blok büyüyor (en fazla ~185 ms), ihtiyacı olmayan cihazda küçük kalıyor.
- **Auto-Tune daha temiz:** Ses artık hızlandırılıp tam periyotlarla geri atılmıyor; sesinin kendi darbelerine hizalı küçük parçalara bölünüp notanın perdesiyle diziliyor. Atlama cızırtısı yok, vibratoda ses notada kalıyor. Notalar artık kromatik: her yarım ses geçerli, şarkının tonu önemli değil. Nota ancak bir sonrakine belirgin yaklaşınca değişiyor. Auto-Tune açıkken mikrofon gecikmesi ~13 ms artıyor.

---

## v1.7.2 (2026-12-17)

### English
- **Export a song with its effects:** The buttons in the music effects section turn the song on Deck A into a WAV, an MP3 or a 9:16 / 16:9 video with the spinning record, with every music effect that is on at that moment. You do not have to play or record it from start to end. In the file, pitch changes the speed too: slowed is really slower, nightcore is really faster. Songs up to 30 minutes work, live streams do not.
- **Video export runs in its own process:** Videos, also mix videos, are now drawn in a separate low-priority process so they do not compete with the sound you are listening to.
- **Export status in English:** Export messages now follow the app language.

### Türkçe
- **Şarkıyı efektleriyle dışa aktar:** Müzik efektleri bölümündeki düğmeler, Deck A'daki şarkıyı o an açık olan bütün müzik efektleriyle WAV, MP3 ya da dönen plaklı 9:16 / 16:9 videoya çevirir. Şarkıyı baştan sona çalıp kaydetmen gerekmez. Dosyada pitch hızı da değiştirir: slowed gerçekten yavaşlar, nightcore gerçekten hızlanır. 30 dakikaya kadar şarkılarda çalışır, canlı yayında çalışmaz.
- **Video ayrı süreçte oluşuyor:** Videolar, mix videosu dahil, artık düşük öncelikli ayrı bir süreçte çiziliyor; dinlediğin sesle yarışmıyor.
- **Dışa aktarma durumu İngilizce de:** Dışa aktarma mesajları artık uygulamanın dilinde görünüyor.

---

## v1.7.1 (2026-12-17)

### English
- **Windows and Linux look like the Mac app:** The web UI was rebuilt to match the native macOS app: same tabs, decks, knobs, colors, settings window and overlay editor, in English and Turkish. It also got clip images by upload, drag and drop for clips, and a layout that fits a phone screen.
- **Overlay editor (web UI):** Theme, font, opacity, corner and element positions now reach the copied OBS URL.
- **Audio dropouts:** Each deck now buffers 30 seconds and reconnects from the same second when a stream drops. Headphones, virtual cable and microphone no longer disturb each other's clock. Songs buffer one second before they start, and seeking no longer mixes in a piece of the old audio.
- **Pitch shift dropouts:** A rounding error could interrupt all audio for a moment while a pitch effect was on.
- **Auto-Tune:** The voice now snaps to the note at once instead of drifting toward it, no longer flickers between two notes, and stays clean without the old doubled sound. Lower amounts keep your vibrato. Notes are still those of C major / A minor.
- **Device selection:** Audio devices are remembered by their permanent ID on macOS (the Bluetooth address for AirPods) and by name on Windows and Linux, so connecting AirPods no longer sends your sound to the wrong device on the next start. If a chosen device is not connected, the default is used until it is back.
- **Auto-Mix:** The next track loads early and starts from its intro, tracks that cannot be opened are skipped, and the current song keeps playing until the next one is ready. If nothing in the list opens, Auto-Mix says so and stops.
- **Stop buttons:** They stop Auto-Mix too, and switching it off and on quickly no longer leaves two mixes running. Starting Smart Mix ends Auto-Mix, so they no longer fight over the decks.
- **Recording level:** Recordings and mix videos no longer get quieter when you turn your own music volume down.
- **Recordings are never lost:** If MP3 conversion fails, the recording is kept as WAV.
- **Broken `config.json`:** Your file is kept as a private, dated backup instead of being overwritten, and the app shows a notice. The backup can contain your Spotify secret, so do not share it.
- **Updater:** A rolled-back update keeps your own uncommitted changes.
- **Automatic package install:** Python packages are installed on start when `requirements.txt` changes. Without internet the app warns you and still opens. The first start after this update can take longer.
- **Deleting a clip asks for confirmation.**
- **Engine logs** show up in the settings window and bug reports on every platform.
- **Titles with apostrophes work again (web UI):** Tracks, playlists and clips such as "Don't Stop Me Now" can be clicked, dragged and renamed.
- **Security (web UI):** Track, playlist, clip and device names and cover URLs are escaped, so a malicious title can no longer run code.
- **Video export on clean installs:** Pillow is now in `requirements.txt`.
- **Auto-Mix with Shuffle:** No longer fails on start.
- **Open last video:** The button opens the file again, and failures are written to the engine log.
- **macOS app icon:** The app shows its icon again and it now matches the logo, also in the downloadable package.
- **Windows with a non-Turkish language:** A log message with a Turkish letter could make the engine drop a request. Settings changed at the same moment no longer fail to save either.
- **macOS builds on older Xcode:** The app's source is split into smaller views, so it also compiles on older Swift versions. The app in the zip now runs on both Apple Silicon and Intel Macs with macOS 14 or later.
- **New look for mix videos:** The turntable is now a real 3D scene with a brushed deck, a black record with the cover on its label, shadows, fixed light reflections and an arm that moves inward with the song. Records are swapped by lifting them off the platter. The video ends with the record turning into the Soundpad Studio logo and the website address.
- **Clean recordings folder:** `SoundpadStudio_Mixes` now shows only audio and video files. Transition data moved to a hidden subfolder, also for older recordings, and videos no longer come with a caption text file.
- **macOS app outside `~/soundpad`:** The app finds its engine next to itself or in the folder it was installed from, then in `~/soundpad`. If it finds none, it tells you what to do instead of waiting forever.
- **Release package:** Includes the video exporter, the OBS overlay and the remaining runtime files.
- **Docs & website:** Correct API token header, download button that leads to the full installer, updated repository links and a complete Turkish translation.

### Türkçe
- **Windows ve Linux da Mac uygulaması gibi görünüyor:** Web arayüzü, macOS uygulamasıyla aynı olacak şekilde yeniden yapıldı: aynı sekmeler, deck'ler, düğmeler, renkler, ayarlar penceresi ve overlay düzenleyici, Türkçe ve İngilizce. Kliplere görsel yükleme, klipleri sürükleyip bırakma ve telefon ekranına sığan düzen de geldi.
- **Overlay düzenleyici (web arayüzü):** Tema, yazı tipi, saydamlık, köşe ve element konumları artık kopyalanan OBS adresine geçiyor.
- **Ses kesintileri:** Her deck artık 30 saniye tamponluyor ve akış koparsa aynı saniyeden yeniden bağlanıyor. Kulaklık, sanal kablo ve mikrofon birbirinin saatini bozmuyor. Şarkılar başlamadan önce bir saniye tamponluyor, sarınca araya eski sesten parça karışmıyor.
- **Pitch efektinde kesinti:** Pitch efekti açıkken bir yuvarlama hatası bütün sesi kısa süre kesebiliyordu.
- **Auto-Tune:** Ses notaya yavaşça kaymak yerine anında oturuyor, iki nota arasında titremiyor ve eski çiftlenmiş tınıyı yapmıyor. Düşük miktarda vibraton korunuyor. Notalar hâlâ C Majör / A Minör dizisinden.
- **Cihaz seçimi:** Ses cihazları macOS'ta kalıcı kimliğiyle (AirPods'ta Bluetooth adresi), Windows ve Linux'ta adıyla hatırlanıyor; AirPods takınca bir sonraki açılışta ses yanlış cihaza gitmiyor. Seçtiğin cihaz takılı değilse geri gelene kadar varsayılan cihaz kullanılıyor.
- **Auto-Mix:** Sıradaki parça önceden yükleniyor ve introsundan başlıyor, açılmayan parçalar atlanıyor, yeni parça hazır olana kadar çalan şarkı sürüyor. Listedeki hiçbir parça açılmazsa Auto-Mix bunu yazıp duruyor.
- **Durdurma düğmeleri:** Auto-Mix'i de durduruyorlar, hızlı kapatıp açınca iki mix birden çalışmıyor. Akıllı Mix başlayınca Auto-Mix kapanıyor, deck'ler için çekişmiyorlar.
- **Kayıt seviyesi:** Müziği kendin için kıstığında kayıt ve mix videosu artık kısılmıyor.
- **Kayıtlar kaybolmuyor:** MP3 dönüşümü başarısız olursa kayıt WAV olarak saklanıyor.
- **Bozuk `config.json`:** Dosyan ezilmek yerine yalnız senin okuyabildiğin, tarihli bir yedeğe alınıyor ve uygulama uyarı gösteriyor. Yedekte Spotify secret olabilir, paylaşma.
- **Güncelleme:** Geri alınan güncelleme, commit'lemediğin kendi değişikliklerini koruyor.
- **Otomatik paket kurulumu:** `requirements.txt` değişince Python paketleri açılışta kuruluyor. İnternet yoksa uygulama uyarıyor ve yine açılıyor. Bu güncellemeden sonraki ilk açılış daha uzun sürebilir.
- **Klip silmeden önce onay isteniyor.**
- **Motor günlüğü** her platformda ayarlar penceresinde ve hata raporunda görünüyor.
- **Kesme işaretli adlar çalışıyor (web arayüzü):** "Don't Stop Me Now" gibi parça, playlist ve klipler yeniden tıklanabiliyor, sürüklenebiliyor ve adlandırılabiliyor.
- **Güvenlik (web arayüzü):** Parça, playlist, klip ve cihaz adları ile kapak URL'leri escape ediliyor; kötü niyetli bir başlık artık kod çalıştıramaz.
- **Temiz kurulumda video dışa aktarma:** Pillow `requirements.txt` dosyasına eklendi.
- **Karıştırma açıkken Auto-Mix:** Artık başlarken hata vermiyor.
- **Son videoyu aç:** Düğme dosyayı yeniden açıyor, hatalar motor loguna yazılıyor.
- **macOS uygulama ikonu:** Uygulama ikonu yeniden görünüyor ve artık logoyla aynı, indirilen pakette de.
- **Dili Türkçe olmayan Windows:** Günlüğe yazılan Türkçe bir harf motorun isteği yarıda bırakmasına yol açabiliyordu. Aynı anda değişen ayarlar da artık kaydedilirken hata vermiyor.
- **macOS derlemesi eski Xcode'da da çalışıyor:** Uygulamanın kaynağı daha küçük görünümlere ayrıldı; eski Swift sürümlerinde de derleniyor. Zip içindeki uygulama artık macOS 14 ve üstünde hem Apple Silicon hem Intel Mac'lerde açılıyor.
- **Mix videolarına yeni görünüm:** Pikap artık gerçek bir 3B sahne: fırçalı metal gövde, etiketinde kapak olan siyah plak, gölgeler, sabit duran ışık yansıması ve şarkıyla birlikte içe kayan kol. Plaklar tabladan kaldırılarak değişiyor. Video sonunda plak Soundpad Studio logosuna dönüşüyor ve site adresi çıkıyor.
- **Temiz kayıt klasörü:** `SoundpadStudio_Mixes` artık yalnızca ses ve video dosyalarını gösteriyor. Geçiş verisi gizli bir alt klasöre taşındı, eski kayıtlarınki de. Videonun yanına açıklama metni dosyası konmuyor.
- **macOS uygulaması `~/soundpad` dışında da çalışıyor:** Uygulama motoru kendi yanında ya da kurulduğu klasörde, sonra `~/soundpad` içinde arıyor. Bulamazsa sonsuza kadar beklemek yerine ne yapman gerektiğini yazıyor.
- **Release paketi:** Video dışa aktarıcı, OBS overlay ve eksik kalan diğer çalışma dosyaları pakette.
- **Dokümanlar ve site:** Doğru API token başlığı, tam kuruluma götüren indirme düğmesi, güncel repo linkleri ve tamamlanmış Türkçe çeviri.

---

## v1.7.0 (2026-12-14)

### English
- **Real-Time Auto-Tune Mic FX (`mic_autotune`):** Added live autocorrelation pitch detection with C Major / A Minor scale quantization and zero-crackling Hann-windowed pitch shifting (`Auto-Tune` preset + `tpain` / `ototune` / `melodic` aliases).
- **3D Perspective Turntable & Picture-Disc Vinyl Mix Video Exporter (`mix_video_exporter.py`):** Renders `9:16` Shorts/Reels/TikTok and `16:9` YouTube MP4s with a 3D angled turntable plinth, Technics-style S-shaped tonearm, spinning picture-disc vinyl swap transition, segmented 32-band LED VU meters, machined crossfader, auto-stripped mid-mix silent gaps, and ready-to-paste `.caption.txt`.
- **Streamer Elements Canvas Upgrade:** Added active layer chips with `×` remove buttons, floating canvas delete badges, right-click context removal, safe-zone guides, and one-click layout reset.
- **Official Organization & Landing Website (`https://soundpad-studio.github.io/`):** Migrated repository to `Soundpad-Studio/soundpad-studio` with an interactive WebGL + GSAP + Web Audio landing page, static HTML docs, and `v1.7.0` macOS `.dmg` installer.

### Türkçe
- **Gerçek Zamanlı Auto-Tune Mikrofon Efekti (`mic_autotune`):** C Majör / A Minör scale yakalamalı canlı perde tespiti ve cızırtısız `Auto-Tune` preseti eklendi (`tpain`, `ototune`, `melodic` kısayollarıyla).
- **3D Açılı Pikap & Picture-Disc Plak Video Dışa Aktarıcı (`mix_video_exporter.py`):** 3D perspektif pikap kasası, S-kıvrımlı pikap kolu, geçişte plak değişimi animasyonu, 32 sütunlu segmentli LED VU metre, otomatik orta sessizlik kesme ve hazır `.caption.txt` üretimi eklendi.
- **Streamer Elements Arayüz İyileştirmesi:** Aktif elementler çubuğuna `×` kaldırma butonları, seçili element üstüne silme rozeti, sağ tık menüsü ve tek tık sıfırlama eklendi.
- **Resmi Organizasyon & Web Sitesi (`https://soundpad-studio.github.io/`):** Repo `Soundpad-Studio/soundpad-studio` altına taşındı; WebGL + GSAP + Web Audio landing sayfası, statik HTML dokümanlar ve `v1.7.0` macOS `.dmg` kurucusu yayınlandı.

---

## v1.6.0 (2026-12-13)

### English
- **Normal Mode vs. DJ Mix Mode Toggle:** Clean single-deck player by default with a one-click top switcher that morphs into the side-by-side **Deck A | Deck B** dual DJ console.
- **Auto-DJ Playlist Mixer with BPM Beatmatching & Pitch Glide (`POST /playlist_automix`):** Automatically mixes playlists between Deck A and Deck B, estimates BPM via NumPy autocorrelation, pitch-matches incoming tracks (`-3.5..+3.5 st`), and smoothly glides pitch back to `0.0 st` during a 6-second crossfade — plus a **Mix Next** instant transition button.
- **One-Click Smooth Crossfade (`◄ A (3s)` / `50/50` / `B ► (3s)`):** Trigger smooth 3-second transitions without dragging, and hear the crossfader live in headphones even while Deck B is in CUE-only mode.
- **Live Mix Recorder (WAV Lossless & MP3 320k):** Record your live Deck A + Deck B + FX mix (with optional `+ Mic`) on a non-blocking background thread to `~/Music/SoundpadStudio_Mixes/`.
- **UI Smoothness & Performance Overhaul:** Added 4s audio device caching, mtime-based changelog caching, `0.5s` non-overlapping polling, slider drag throttling, and modular SwiftUI deck views.
- **One-Click Auto-Installers & Open-Source Community Kit:** Added `install_macos.sh`, `install_windows.bat`, `install_linux.sh`, cross-platform GitHub Actions CI, `CONTRIBUTING.md`, `SECURITY.md`, `ROADMAP.md`, `SUPPORT.md`, `CODE_OF_CONDUCT.md`, `THIRD_PARTY_NOTICES.md`, and static website prep under `website/`.

### Türkçe
- **Normal Çalma ve DJ Mix Modu Geçişi:** Varsayılan olarak sade tek oynatıcı, üstteki tek tıkla yan yana **Deck A | Deck B** çift DJ masasına dönüşür.
- **BPM / Pitch Uyumlu Auto-DJ Playlist Mikseri (`Playlisti Mixle`):** Listedeki şarkıları Deck A ↔ Deck B arasında otomatik mixler; gelen ve giden şarkının BPM'ini tahmin edip pitch'i eşitleyerek 6 saniyelik yumuşak crossfade yapar ve pitch'i doğal tonuna (`0.0 st`) kaydırır.
- **Tek Tıkla Yumuşak Crossfade (`◄ A (3s)` / `50/50` / `B ► (3s)`):** Sürüklemekle uğraşmadan 3 saniyede pürüzsüz geçiş yapar; artık CUE modundayken bile kulaklıkta crossfader anında duyulur.
- **Canlı Mix Kaydedici (MP3 320k & WAV Lossless):** Deck A + Deck B + FX mixini (isteğe bağlı `+ Mik` ile) sesi bozmadan `~/Music/SoundpadStudio_Mixes/` klasörüne kaydeder.
- **Arayüz Akıcılık & Performans Güncellemesi:** 4 saniyelik cihaz cache'i, mtime changelog cache'i, çakışmasız `0.5s` polling ve slider throttle ile kasma/ısınma giderildi.
- **Tek Tıkla Kurulum Scriptleri & Açık Kaynak Topluluk Altyapısı:** `install_macos.sh`, `install_windows.bat`, `install_linux.sh`, GitHub Actions CI, topluluk dokümanları ve statik web sitesi (`website/`) eklendi.

---

## v1.5.0 (2026-12-13)

### English
- **Localhost API Security Hardening:** Added per-installation random API token (`~/.byk1lla_api_token`, `0600`), `X-Studio-Token` + `HttpOnly; SameSite=Strict` session cookie authentication on all POST endpoints, strict Host/Origin/Referer validation (DNS rebinding & CSRF protection), `Content-Type: application/json` enforcement, body size limits (`1 MiB` JSON / `32 MiB` upload), and strict numeric/boolean/range validation.
- **Safe Media & File Management:** Added magic-byte format verification for audio/video uploads & imports, path traversal blocking (`realpath` containment), non-overwriting unique filenames, atomic file/config writes (`0600`), and guaranteed temporary file cleanup.
- **Safer Auto-Updater & Shell-Free Restart:** Replaced shell string interpolation in restart with `shell=False` process spawning, added `py_compile` & `swiftc` verification with binary `.bak` backup and automatic `git reset --hard` rollback on failed updates, and synchronized versions across all files (`1.5.0`).
- **Automated Security & Concurrency Test Suite:** Added `tests/test_engine.py` covering auth, CSRF/Host checks, malformed/oversized payloads, traversal, upload format validation, queue/Deck A+B/crossfader state, config persistence, update rollback, and concurrent stress tests.

### Türkçe
- **Localhost API Güvenlik Sertleştirmesi:** Kurulum başına rastgele API token (`~/.byk1lla_api_token`, `0600`), tüm POST uç noktalarında `X-Studio-Token` + `HttpOnly; SameSite=Strict` oturum çerezi doğrulaması, Host/Origin/Referer kontrolü (DNS rebinding ve CSRF koruması), `Content-Type: application/json` zorunluluğu, boyut limitleri ve kesin tip/aralık doğrulaması eklendi.
- **Güvenli Medya ve Dosya Yönetimi:** Ses/video yüklemelerinde gerçek format (magic-byte) doğrulaması, path traversal engeli, üzerine yazmayı önleyen benzersiz dosya isimlendirme, atomik dosya/ayar yazımı (`0600`) ve kesin geçici dosya temizliği eklendi.
- **Güvenli Güncelleme & Shell'siz Yeniden Başlatma:** `shell=False` yeniden başlatma, başarısız Python/Swift derlemesinde otomatik `.bak` yedek ve `git reset --hard` geri alma (rollback) eklendi, tüm dosyalarda sürüm `1.5.0` olarak eşitlendi.
- **Otomatik Güvenlik & Eşzamanlılık Test Paketi:** `tests/test_engine.py` eklendi ve tüm güvenlik, dosya, kuyruk, Deck A/B ve stres testleri çalıştırıldı.

---

## v1.4.0 (2026-12-13)

### English
- **Pro DJ CUE (Headphone Preview) vs ON AIR (Mic / Discord) Routing:** Independently toggle **Headphone** and **ON AIR (Mic)** on both Deck A and Deck B! Cue up Deck B privately in your headphones while Deck A plays live to Discord/Roblox, then switch Deck B **ON AIR** when your drop is ready.
- **Drag & Drop Tracks to Deck A or Deck B:** Grab any search/playlist track and drop it directly onto **Deck A** or **Deck B** (works on macOS SwiftUI and Windows/Linux Web UI).
- **DJ Timestamp & CUE Point Controls:** Jump `-10s`, `-5s`, `+5s`, `+10s`, type any exact `mm:ss` timestamp, and save/jump to a **CUE point (`SET CUE` / `▶ CUE`)** on both Deck A and Deck B.
- **Prominent Card-Based Patch Notes:** Added a top-bar **What's New** button with clean, language-filtered release cards.

### Türkçe
- **Gerçek DJ Mikseri — Kulaklık CUE (Sadece Bana) & ON AIR (Discord/Mic) Yönlendirme:** Deck A ve Deck B için ayrı ayrı **Kulaklık** ve **ON AIR (Mic)** butonları! Deck A Discord/Roblox'ta canlı çalarken, Deck B'yi **Sadece Bana (CUE)** modunda kulaklığında dinleyip hazırlayabilir, tam zamanı gelince **ON AIR** açıp yayına verebilirsin.
- **Sürükle-Bırak ile Deck A / Deck B'ye Şarkı Atma:** Arama veya playlist sonuçlarından herhangi bir şarkıyı tutup doğrudan **Deck A** veya **Deck B** üzerine sürükleyip bırakabilirsin (macOS + Windows/Linux).
- **DJ Dakika/Saniye & CUE Noktası Kontrolleri:** Her iki deck'te **`-10s` `-5s` `+5s` `+10s`** atlama, **`mm:ss`** ile tam dakikaya gitme ve **`CUE KAYDET` / `▶ CUE`** ile anında drop noktasına dönme eklendi.
- **Göz Önünde Kartlı Yama Notları:** Üst bara **`✨ Yama Notları`** butonu ve dile göre filtrelenmiş okunaklı sürüm kartları eklendi.

---

## v1.3.0 (2026-12-13)

### English
- **DJ Mashup / Deck B Live Song Mixer:** Play two songs simultaneously (e.g. *Sade – Kiss of Life* on Deck A + *MF DOOM – Doomsday* on Deck B)! Includes an equal-center **Crossfader (Deck A ◄═══► Deck B)**, **Deck B Mode** (`Full Mix`, `Vocal Focus` EQ, `Beat / Bass` EQ), independent **Deck B Pitch (`-12..+12 st`)**, **Deck B Volume**, Seek Bar, and **"Mix in Deck B (Mashup)"** in every track's right-click / `⋯` menu.
- **In-App Patch Notes Viewer:** Click the top-bar **`v1.3.0 • Notes`** badge (or Settings → Patch Notes) to read full bilingual EN/TR patch notes directly inside the app.

### Türkçe
- **DJ Mashup / Deck B Canlı Şarkı Mixleyici:** Aynı anda 2 şarkıyı üst üste çalıp canlı mixle (örn. Deck A'da *Sade – Kiss of Life*, Deck B'de *MF DOOM – Doomsday*)! **Crossfader (Deck A ◄═══► Deck B)**, **Deck B Modu** (`Tam Şarkı`, `Vokal Öne Çıkar`, `Beat / Bass`), bağımsız **Deck B Pitch (`-12..+12 st`)**, **Deck B Ses**, süre çubuğu ve şarkı menüsünde tek tık **"Deck B'de Mixle (Mashup)"** eklendi.
- **Uygulama İçi Yama Notları Penceresi:** Üst bardaki **`v1.3.0 • Notlar`** rozetine (veya Ayarlar → Yama Notları) tıklayarak tüm Türkçe/İngilizce yama notlarını direkt uygulama içinde okuyabilirsin.

---

## v1.2.1 (2026-12-13)

### English
- **12 New DSP Sound Effects (20 Mic FX + 14 Music FX total):**
  - **6 New Music FX:** `Vaporwave`, `Outside Club` (muffled heavy bass), `Psychedelic (Phaser)`, `Mega Bass`, `Vintage Phone`, `Cathedral`.
  - **6 New Mic FX:** `Darth Vader`, `Ghost`, `Telephone`, `Giant / Titan`, `Cyberpunk (Phaser + Glitch)`, `Podcast Pro` (Compressor + Warm EQ).
- **Version Badge & Automatic GitHub Updater:** Displays current app version (`v1.2.1`) in the top bar, automatically checks GitHub Releases on startup (`POST /check_update`), and supports one-click in-app updates (`POST /apply_update`) + direct Patch Notes access.
- **Give Feedback & Report a Bug:** Added top-bar feedback shortcut (`💬`) and Settings buttons linking directly to GitHub Issue Templates (`Bug Report` and `Feature Request`).
- **Bilingual Patch Notes (`CHANGELOG.md`):** Added full English & Turkish release notes.

### Türkçe
- **12 Yeni Canlı Ses Efekti (Toplam 20 Mikrofon FX + 14 Şarkı FX):**
  - **6 Yeni Şarkı Efekti:** `Vaporwave`, `Kulüp Dışı (Outside Club)`, `Psychedelic (Phaser)`, `Mega Bass`, `Eski Telefon`, `Katedral`.
  - **6 Yeni Mikrofon Efekti:** `Darth Vader`, `Hayalet (Ghost)`, `Eski Telefon`, `Dev / Titan`, `Cyberpunk`, `Yayıncı Pro (Podcast — Compressor + Sıcak EQ)`.
- **Sürüm Rozeti ve Otomatik GitHub Güncelleme Sistemi:** Üst barda aktif sürüm (`v1.2.1`) görünür, açılışta GitHub Releases üzerinden yeni sürümü otomatik kontrol eder (`POST /check_update`) ve uygulama içinden tek tıkla güncelleme (`POST /apply_update`) + Yama Notları erişimi sunar.
- **Geri Bildirim ve Hata Bildirimi (GitHub Issues):** Üst bara ve Ayarlar menüsüne doğrudan GitHub Hata Bildirimi / Özellik Önerisi şablonlarına yönlendiren butonlar eklendi.
- **İki Dilli Yama Notları (`CHANGELOG.md`):** Tüm sürümler için İngilizce ve Türkçe yama notları eklendi.

---

## v1.2.0 (2026-12-13)

### English
- **Cross-Platform Auto-Setup Audio Engine (`POST /auto_setup`):** Automatically detects the best real Headphones (`OUT`), Microphone (`MIC`), and Virtual Cable (`VB-Cable` on Windows, `BlackHole 2ch` on macOS, auto-created `Soundpad_SEND` via `pactl` on Linux).
- **Automatic 48 kHz / 44.1 kHz Sample-Rate Fallback & Real-Time Resampling:** Fixes silent/unopenable streams on Windows WASAPI and Linux PipeWire/PulseAudio 48 kHz devices.
- **Windows HostAPI & Binary Fixes:** Filters unstable `WDM-KS` devices on Windows, prioritizes WASAPI/DirectSound, resolves `.venv\Scripts\*.exe`, and opens `BH_IN` only when gain > `0%`.
- **Music Playback Stability Overhaul:** Added session generation IDs (eliminating track-switch race conditions), `ffmpeg` auto-reconnect (`-reconnect 1`), 4.1s backpressure buffering, and early-EOF auto-resume so tracks never drop or skip randomly.
- **Track Menu Icon (`⋯` / `⋮`) & Expanded Windows/Linux Guides:** Added clickable menu icon next to tracks and full troubleshooting tables in `docs/GUIDE_WINDOWS.md` and `docs/GUIDE_LINUX.md`.

### Türkçe
- **Çapraz Platform Otomatik Ses Kurulumu (`POST /auto_setup`):** Windows (`VB-Cable`), Linux (otomatik `pactl` `Soundpad_SEND`) ve macOS (`BlackHole 2ch`) için en iyi Kulaklık, Mikrofon ve Sanal Kablo cihazlarını otomatik seçer.
- **Otomatik 48 kHz / 44.1 kHz Sample Rate & Canlı Resampling:** Windows WASAPI ve Linux PipeWire/PulseAudio 48 kHz cihazlarda ses gelmeme/açılmama sorunu kökten çözüldü.
- **Windows HostAPI & Binary Düzeltmeleri:** Sorunlu `WDM-KS` cihazları filtrelendi, `.venv\Scripts\*.exe` çözümlemesi eklendi, `BH_IN` sadece ses seviyesi > `%0` iken açılıyor.
- **Müzik Akışı Stabilite İyileştirmesi:** Nesil kimliği (`music_session_id`), `ffmpeg` otomatik yeniden bağlanma, 4.1 saniyelik kesintisiz tampon ve erken kopmada kaldığı saniyeden devam etme eklendi.
- **Şarkı Menü İkonu (`⋯` / `⋮`) ve Detaylı Windows/Linux Rehberleri:** Şarkıların yanına tıklanabilir menü ikonu ve kapsamlı sorun giderme tabloları eklendi.

---

## v1.1.0 (2026-12-13)

### English
- **Full Windows & Linux Desktop UI (`web/index.html`, `launcher.py`, `start_windows.bat`, `start_linux.sh`):** Borderless Chrome/Edge/Chromium `--app` studio window served locally on `http://127.0.0.1:18492`.
- **Track Right-Click Context Menu & Play Queue:** Play Now, Play Next, Add to Queue, and Copy Title & Artist on both macOS SwiftUI and Windows/Linux UI.
- **3-Second Repeat-to-Stop & Custom Global Stop Hotkey:** Pressing the same soundpad clip within 3 seconds stops it; customizable extra global stop key alongside `Esc`.
- **Turkish UI Screenshots:** Added Turkish screenshots (`docs/screenshots/tr/`) featuring *Wegh – Şefaat*.

### Türkçe
- **Tam Windows ve Linux Masaüstü Arayüzü (`web/index.html`, `launcher.py`, `start_windows.bat`, `start_linux.sh`):** Adres çubuksuz uygulama penceresi modunda (`http://127.0.0.1:18492`) çalışan tam stüdyo arayüzü.
- **Şarkılara Sağ Tık Menüsü & Çalma Sırası (Queue):** Şimdi Çal, Hemen Sonra Çal, Sıraya Ekle ve Şarkı Adını Kopyala.
- **3 Saniye Kuralı & Özel Genel Durdurma Tuşu:** Aynı efekte 3 saniye içinde tekrar basınca 2. kez çalmaz, durdurur; `Esc` yanına özel durdurma tuşu atanabilir.
- **Türkçe Arayüz Ekran Görüntüleri:** `README.tr.md` için *Wegh – Şefaat* ile Türkçe SS'ler eklendi.

---

## v1.0.1 (2026-12-13)

### English
- **Custom Soundboard Clip Names (`POST /rename`):** Rename clip display labels inline without renaming files on disk.
- **One-Click Press-to-Bind Hotkeys:** Click **Set Key** and press any key (`Backspace` to clear, `Esc` to cancel).
- **Secure In-App Spotify API Credentials:** Masked `SecureField` / password input saved locally to `config.json` (`0600` permissions), never leaked in API responses.
- **Turkish Guide (`README.tr.md`) & English Retina Screenshots** featuring *Rick Astley – Never Gonna Give You Up*.

### Türkçe
- **Özel Soundboard Klip İsimleri (`POST /rename`):** Dosya adını değiştirmeden klip adını kart üzerinden düzenleme.
- **Tek Tıkla Kısayol Tuşu Atama:** `Tuş Ata` butonuna basıp klavyeden tuşa basmak yeterli.
- **Güvenli Spotify API Anahtar Paneli:** Ayarlar'dan maskeli şekilde girilip sadece yerel `config.json` (`0600`) içine kaydedilir.
- **Türkçe Rehber (`README.tr.md`) ve İngilizce Retina Ekran Görüntüleri.**

---

## v1.0.0 (2026-12-13)

### English
- Initial public open-source release under MIT License: Native macOS SwiftUI Studio App, Apple Media Keys & Now Playing, 5-Channel Real-Time Audio Mixer, Live Music FX (8 presets + 5 sliders), Live Mic FX (14 presets + 7 sliders via Spotify Pedalboard), Spotify/YouTube/SoundCloud streaming, and Soundpad board.

### Türkçe
- MIT Lisansı ile ilk açık kaynak sürüm: Native macOS SwiftUI uygulaması, Apple Medya Tuşları & Now Playing, 5 Kanallı Mikser, Canlı Şarkı FX (8 preset + 5 slider), Canlı Mikrofon FX (14 preset + 7 slider), Spotify/YouTube/SoundCloud akışı ve Soundpad.
