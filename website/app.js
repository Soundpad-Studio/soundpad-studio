/* Soundpad Studio — Awwwards WebGL + GSAP + Lenis + Web Audio Engine */
(() => {
  // 0. EN/TR
  const TR = {
    sub: "CUE / ON AIR kulaklık yönlendirmeli Çift Deck DJ mikser, gerçek zamanlı Auto-Tune dahil 21 canlı mikrofon efekti, 14 şarkı efekti, OBS Streamer Elements, SheekBot ve 3D plak video dışa aktarıcı.",
    ctaGh: "GITHUB REPO",
    s1k: "STÜDYO MİMARİSİ",
    s1t: "Donanım gibi tepkili. Düşük gecikmeli canlı ses için tasarlandı.",
    b1t: "Çift Deck DJ & Akıllı Mix",
    b1d: "Deck A ve B’ye parça sürükle, kulaklıkta gizlice ön dinle (CUE), Crossfader ile harmanla veya tek tık Akıllı Mix yap.",
    b2t: "21 Mic FX + Canlı Auto-Tune",
    b2d: "Gerçek zamanlı otokorelasyon Auto-Tune, Pedalboard reverb/chorus/eko, Robot mod, Bitcrush ve Noise Gate.",
    b3t: "14 Canlı Şarkı Efekti",
    b3d: "Spotify, YouTube veya yerel parçaları anında Slowed + Reverb, Nightcore, 8D Çevresel ve Bass Boost’a çevir.",
    b4t: "Streamer Elements & SheekBot",
    b4d: "Sürükle-bırak OBS/SIGIL overlay editörü ve port açmadan Twitch/Kick/YouTube !pad & !fx canlı chat tetikleyicileri.",
    b5t: "3D Plak Mix Video Dışa Aktarıcı",
    b5d: "Mixlerini 3D açılı pikap, S-kol, picture-disc plak değişimi ve hazır açıklamayla 9:16 Shorts/Reels MP4’e çevir.",
    s2k: "ARAYÜZ",
    s2t: "macOS’ta Native SwiftUI. Windows & Linux’ta birebir Masaüstü Web UI.",
    s3k: "REHBERLER & KURULUM",
    s3t: "Platform kurulum rehberleri, tam kullanım kılavuzu ve tek satır kurulum.",
    s4k: "GELİŞTİRİCİ & ENTEGRASYONLAR",
    s4t: "OBS, SheekBot, Spotify veya kendi otomasyon scriptlerini bağla.",
    s5k: "SÖZLEŞMELER, GÜVENLİK & LİSANS",
    s5t: "Şeffaf açık kaynak lisansı ve yerel-öncelikli güvenlik politikası.",
    nav1: "Özellikler",
    nav2: "Arayüz",
    nav3: "Rehberler",
    nav4: "Entegrasyonlar",
    nav5: "Yasal",
    navPlay: "▶ SESİ ÇAL",
    heroPlay: "▶ CANLI SYNTH ÇAL",
    kick: "AÇIK KAYNAK • MACOS • WINDOWS • LINUX",
    h1a: "MİKROFONUN",
    h1b: "<span class=\"accent\">&amp; DECK’LERİN</span>",
    h1c: "CANLI STÜDYO.",
    ctaDl: "İNDİR",
    dkTop: "CANLI KONSOL // WEB AUDIO",
    vidCap: "Uygulamanın mix video dışa aktarıcısıyla üretildi. Demo ses sentetik, video sessiz oynar.",
    mq1: "ÇİFT DECK DJ MİKSER",
    mq2: "GERÇEK ZAMANLI AUTO-TUNE",
    mq3: "21 CANLI MİKROFON EFEKTİ",
    mq4: "OBS YAYIN ELEMANLARI",
    mq5: "3D PLAK VİDEO",
    mq6: "UYGULAMADA TELEMETRİ YOK",
    n1: "01 // DJ MOTORU",
    n2: "02 // SES DSP",
    n3: "03 // MÜZİK EFEKTLERİ",
    n4: "04 // YAYIN",
    n5: "05 // İÇERİK",
    c1: "01 // WEB ARAYÜZÜ (WIN/LINUX) — DJ MIX MODU &amp; MÜZİK EFEKTLERİ",
    c2: "02 // WEB ARAYÜZÜ (WIN/LINUX) — 21 MİKROFON EFEKTİ, AUTO-TUNE &amp; YÖNLENDİRME",
    c3: "03 // STREAMER ELEMENTS — OBS OVERLAY &amp; SHEEKBOT SSE",
    c4: "04 // AYARLAR — SPOTIFY API, DSP &amp; MOTOR LOGLARI",
    g1t: "macOS ve BlackHole 2ch",
    g1d: "Native SwiftUI stüdyo, Apple medya tuşları, Denetim Merkezi’nde çalan parça ve sanal kablo yönlendirme.",
    g1l: "MACOS REHBERİNİ OKU →",
    g2t: "Windows ve WASAPI",
    g2d: "Otomatik VB-Cable ve çoklu cihaz örnekleme hızı eşitlemeli masaüstü başlatıcı (start_windows.bat).",
    g2l: "WINDOWS REHBERİNİ OKU →",
    g3t: "Linux ve PulseAudio",
    g3d: "install_linux.sh ve start_linux.sh ile otomatik sanal çıkış ve loopback kurulumu.",
    g3l: "LINUX REHBERİNİ OKU →",
    instP: "Yerelde <code>127.0.0.1:18492</code> üzerinde çalışır. Adım adım tam kılavuz mu lazım?",
    rel: "SÜRÜMLER →",
    ug: "KULLANIM KILAVUZU (EN) →",
    copy: "KOPYALA",
    copyS: "KODU KOPYALA",
    dt1: "YEREL REST API",
    cfL: "KARŞILAŞTIRMA &amp; SSS",
    cfT: "Üreticiler neden Soundpad Studio’ya geçiyor?",
    th1: "ÖZELLİK",
    th3: "TİPİK ÜCRETLİ ALTERNATİFLER",
    r1a: "Fiyat ve Lisans",
    r1b: "Ücretsiz • Açık Kaynak (GPL-3.0)",
    r1c: "Ücretli / Aylık Abonelik",
    r2a: "Platformlar",
    r2b: "macOS 14+ Native + Windows + Linux",
    r2c: "Yalnız Windows ya da kısmi Mac",
    r3a: "Çift Deck DJ + CUE/ON AIR",
    r3b: "Dahili + Akıllı Mix",
    r3c: "Yok",
    r4a: "Canlı Auto-Tune ve 21 Mikrofon Efekti",
    r4b: "Gerçek Zamanlı Pedalboard + NumPy",
    r4c: "Ücretli Pro Paket",
    r5a: "OBS Overlay ve 3D Video",
    r5b: "Dahili Görsel Tuval + MP4",
    r5c: "Ayrı araçlar gerekir",
    r6a: "Telemetri / Bulut Hesabı",
    r6b: "Uygulamada telemetri yok, hesap yok",
    r6c: "Hesap + Bulut Takibi",
    q1: "Soundpad Studio ücretsiz ve açık kaynak mı?",
    a1: "Evet. GNU GPL-3.0 ile yayınlanır; reklam ve ücretli kilit yoktur. Uygulama telemetri göndermez ve sesi yerelde işler; yalnızca müzik arama, güncelleme kontrolü ve SheekBot gibi özellikler için internete çıkar.",
    q2: "macOS, Windows ve Linux’ta çalışıyor mu?",
    a2: "Evet. macOS 14+ üzerinde medya tuşları ve BlackHole 2ch destekli native SwiftUI uygulaması; Windows 10/11 ve Linux’ta otomatik VB-Cable ve PipeWire kurulumlu aynı düzende masaüstü web arayüzü çalışır.",
    q3: "Gerçek zamanlı Auto-Tune nasıl çalışıyor?",
    a3: "<code>LiveMicDSP</code>, perdeni her ses bloğunda birkaç kez ölçer, en yakın C Majör / A Minör notasına oturtur ve sesi tam periyotlarla kaydırır; böylece ses çiftlenmez. Miktar ayarı ne kadar sert oturacağını belirler.",
    q4: "Twitch ve Kick izleyicileri klipleri nasıl tetikliyor?",
    a4: "Ayarlar’a <a href=\"https://sheekbot.com\" target=\"_blank\" rel=\"noopener\">SheekBot</a> token’ını gir; canlı <code>!pad</code> ve <code>!fx</code> olayları giden HTTPS bağlantısıyla gelir, modemde port açman gerekmez.",
    l1t: "GNU GPL-3.0 LİSANSI",
    l1d: "Ücretsiz ve açık kaynak copyleft lisans. İncele, çatalla, özgürce dağıt.",
    l2t: "GÜVENLİK VE GİZLİLİK",
    l2d: "Yalnız 127.0.0.1, kuruluma özel API token, uygulamada telemetri yok, açık bildirimi.",
    l3t: "ÜÇÜNCÜ TARAF BİLDİRİMLERİ",
    l3d: "Pedalboard, Spotipy, yt-dlp, NumPy, Three.js, GSAP ve Lenis lisans bilgileri.",
    l4t: "KATKI VE DAVRANIŞ KURALLARI",
    l4d: "Pull request kuralları, davranış kuralları, destek politikası ve yol haritası.",
    f1: "KILAVUZ",
    f2: "YOL HARİTASI",
    f3: "YAMA NOTLARI",
    f4: "DAVRANIŞ KURALLARI",
    f5: "DESTEK",
    f6: "SORUN GİDERME",
    how: "Nasıl çalıştığına bak →",
    hear: "Efektleri dinle →",
    aT: "Buraya ne için geldin?",
    a1h: "Yayın ya da arkadaşlarla oyun",
    a1p: "Sesini, müziği ve klipleri Discord’a ve OBS’e gönder. Overlay ekle, sohbet ses tetiklesin.",
    a1l: "DISCORD VE OBS’İ KUR →",
    a2h: "Miks yapmak ya da söylemek",
    a2p: "İki şarkıyı birleştir, kurmadan önce her efekti dinle, sonucu kaydedip videoya çevir.",
    a2l: "DJ MİKSER SAYFASINI AÇ →",
    a3h: "Üstüne bir şey yazmak",
    a3p: "Stüdyoyu Stream Deck’ten ya da bir script’ten yerel HTTP API ile yönet. Kaynak kod GPL-3.0 ile açık.",
    a3l: "YEREL API’YE BAK →",
    q5: "Yayın duymadan şarkı hazırlayabilir miyim?",
    a5: "Evet. O deck’te ON AIR’i kapat, Kulaklık’ı aç. ON AIR yapana kadar yalnız sen duyarsın. <a href=\"dj-mixer\" data-tr-href=\"tr/dj-mikser\">İki deck nasıl çalışır</a>",
    q6: "Slowed ya da 8D sürümü kaydedebilir miyim?",
    a6: "Evet. Efektler WAV ya da MP3 kaydına girer, ondan video da çıkarabilirsin. Canlı efektler tonu değiştirir, hızı değil. <a href=\"recording-video\" data-tr-href=\"tr/kayit-ve-video\">Kayıt ve video</a>",
    q7: "İki şarkının BPM’ini eşitliyor mu?",
    a7: "Hayır. BPM’i tahmin edip gösterir ve şarkılar arasında yumuşak geçer, ama tempolarını ya da tonlarını eşitlemez.",
    q8: "Bir şey çalışmıyor, nereye bakayım?",
    a8: "<a href=\"troubleshooting\" data-tr-href=\"tr/sorun-giderme\">Sorun giderme sayfasından</a> başla: ses gelmemesi, mikrofon, Discord, Bluetooth kulaklık ve Spotify girişi orada.",
  };
  // JS'in sonradan bastığı metinler
  const DYN = {
    en: { soundOn: '● SOUND ON', synthStop: '❚❚ STOP LIVE SYNTH', copied: 'COPIED ✓', chA: 'CH-A ON AIR', chB: 'CH-B ON AIR', mixing: 'MIXING A → B' },
    tr: { soundOn: '● SES AÇIK', synthStop: '❚❚ SYNTH’İ DURDUR', copied: 'KOPYALANDI ✓', chA: 'CH-A YAYINDA', chB: 'CH-B YAYINDA', mixing: 'MİKSLENİYOR A → B' }
  };
  // İngilizce metnin tek kaynağı index.html
  const EN = {};
  document.querySelectorAll('[data-i18n]').forEach((el) => { EN[el.dataset.i18n] = el.innerHTML; });
  let lang = 'en';
  try { if (localStorage.getItem('sp_site_lang') === 'tr') lang = 'tr'; } catch (_) { /* depolama kapalıysa İngilizce */ }
  const label = (key) => (lang === 'tr' && TR[key]) || EN[key];

  function applyLang() {
    document.documentElement.lang = lang;
    const btn = document.getElementById('langBtn');
    btn.textContent = lang === 'en' ? 'TR' : 'EN';
    btn.setAttribute('aria-label', lang === 'en' ? 'Türkçe' : 'English');
    document.querySelectorAll('[data-i18n]').forEach((el) => { el.innerHTML = label(el.dataset.i18n); });
    document.querySelectorAll('[data-tr-href]').forEach((el) => {
      el.dataset.enHref ??= el.getAttribute('href');
      el.setAttribute('href', lang === 'tr' ? el.dataset.trHref : el.dataset.enHref);
    });
    paintAudioButtons();
    window.updateDeckUi();
    window.setDevTab(curDevTab, document.querySelector('.dev-tab.active'));
  }
  window.toggleLang = () => {
    lang = lang === 'en' ? 'tr' : 'en';
    try { localStorage.setItem('sp_site_lang', lang); } catch (_) { /* seçim bu ziyaret için geçerli */ }
    applyLang();
  };

  // 1. Lenis Smooth Scroll
  let lenis = null;
  if (typeof Lenis !== 'undefined') {
    lenis = new Lenis({ duration: 1.15, easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)), smoothWheel: true });
    function raf(time) { lenis.raf(time); requestAnimationFrame(raf); }
    requestAnimationFrame(raf);
    if (typeof gsap !== 'undefined' && typeof ScrollTrigger !== 'undefined') {
      lenis.on('scroll', ScrollTrigger.update);
    }
  }

  // 2. Custom Magnetic Cursor
  const dot = document.querySelector('.cursor-dot');
  const ring = document.querySelector('.cursor-ring');
  let mx = window.innerWidth / 2, my = window.innerHeight / 2;
  let rx = mx, ry = my;
  window.addEventListener('mousemove', (e) => {
    mx = e.clientX; my = e.clientY;
    if (dot) { dot.style.left = mx + 'px'; dot.style.top = my + 'px'; }
  });
  function animCursor() {
    rx += (mx - rx) * 0.16;
    ry += (my - ry) * 0.16;
    if (ring) { ring.style.left = rx + 'px'; ring.style.top = ry + 'px'; }
    requestAnimationFrame(animCursor);
  }
  animCursor();

  document.querySelectorAll('[data-cursor]').forEach((el) => {
    el.addEventListener('mouseenter', () => {
      if (!ring) return;
      ring.classList.add('active');
      ring.textContent = el.getAttribute('data-cursor') || '';
    });
    el.addEventListener('mouseleave', () => {
      if (!ring) return;
      ring.classList.remove('active');
      ring.textContent = '';
    });
  });

  // Magnetic pull on buttons
  document.querySelectorAll('.mag-btn').forEach((btn) => {
    btn.addEventListener('mousemove', (e) => {
      const r = btn.getBoundingClientRect();
      const dx = (e.clientX - (r.left + r.width / 2)) * 0.22;
      const dy = (e.clientY - (r.top + r.height / 2)) * 0.22;
      btn.style.transform = `translate(${dx}px, ${dy}px)`;
    });
    btn.addEventListener('mouseleave', () => { btn.style.transform = ''; });
  });

  // 3. Web Audio API Live Synth / Beat Demo (drives Three.js + VU Meter)
  let audioCtx = null, analyser = null, freqData = null, isAudioPlaying = false, beatTimer = null;
  let currentFx = 'clean';
  let crossfaderVal = 0;

  function ensureAudio() {
    if (!audioCtx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      audioCtx = new AC();
      analyser = audioCtx.createAnalyser();
      analyser.fftSize = 64;
      analyser.smoothingTimeConstant = 0.78;
      analyser.connect(audioCtx.destination);
      freqData = new Uint8Array(analyser.frequencyBinCount);
    }
    if (audioCtx.state === 'suspended') audioCtx.resume();
  }

  function triggerSynthStep(step) {
    if (!audioCtx || !isAudioPlaying) return;
    const now = audioCtx.currentTime;
    const cf = crossfaderVal / 100.0;

    // Deck A: sıcak akor / bas | Deck B: sert hip-hop lead
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    const filter = audioCtx.createBiquadFilter();

    const notesA = [130.81, 155.56, 174.61, 196.00]; // C3 Eb3 F3 G3
    const notesB = [261.63, 311.13, 349.23, 392.00]; // C4 Eb4 F4 G4
    let baseFreq = cf < 0.5 ? notesA[step % 4] : notesB[(step * 2) % 4];
    if (currentFx === 'darth_vader') baseFreq *= 0.65;
    if (currentFx === 'autotune') baseFreq *= (step % 2 === 0 ? 1.0 : 1.122);

    osc.type = currentFx === 'robot' ? 'sawtooth' : (cf > 0.5 ? 'square' : 'triangle');
    osc.frequency.setValueAtTime(baseFreq, now);
    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(currentFx === 'robot' ? 1800 : 950 + cf * 900, now);

    gain.gain.setValueAtTime(0.001, now);
    gain.gain.exponentialRampToValueAtTime(0.11, now + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.34);

    osc.connect(filter);
    filter.connect(gain);
    gain.connect(analyser);
    osc.start(now);
    osc.stop(now + 0.36);

    // Kick on beat 0 & 2
    if (step % 2 === 0) {
      const k = audioCtx.createOscillator();
      const kg = audioCtx.createGain();
      k.type = 'sine';
      k.frequency.setValueAtTime(128, now);
      k.frequency.exponentialRampToValueAtTime(38, now + 0.14);
      kg.gain.setValueAtTime(0.24, now);
      kg.gain.exponentialRampToValueAtTime(0.001, now + 0.18);
      k.connect(kg);
      kg.connect(analyser);
      k.start(now);
      k.stop(now + 0.2);
    }
  }

  function paintAudioButtons() {
    const btn = document.getElementById('navAudioBtn');
    btn.classList.toggle('active-audio', isAudioPlaying);
    btn.textContent = isAudioPlaying ? DYN[lang].soundOn : label('navPlay');
    document.getElementById('heroPlayBtn').textContent = isAudioPlaying ? DYN[lang].synthStop : label('heroPlay');
  }

  window.toggleDemoAudio = () => {
    if (!isAudioPlaying) {
      ensureAudio();
      isAudioPlaying = true;
      let step = 0;
      triggerSynthStep(step++);
      beatTimer = setInterval(() => triggerSynthStep(step++), 380);
    } else {
      isAudioPlaying = false;
      clearInterval(beatTimer);
    }
    paintAudioButtons();
  };

  // 4. Three.js Audio-Reactive 3D Vinyl Rings & Particle Field
  const canvas = document.getElementById('webglBg');
  let bassEnergy = 0.0;
  if (canvas && typeof THREE !== 'undefined') {
    const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(window.innerWidth, window.innerHeight);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.1, 100);
    camera.position.set(0, 0.6, 5.4);

    const group = new THREE.Group();
    scene.add(group);

    // 3D Torus Knot / Vinyl Wave Core
    const geo = new THREE.TorusGeometry(1.55, 0.025, 24, 160);
    const matA = new THREE.MeshBasicMaterial({ color: 0xff5e1a, wireframe: false, transparent: true, opacity: 0.72 });
    const ringMain = new THREE.Mesh(geo, matA);
    group.add(ringMain);

    const ring2 = new THREE.Mesh(
      new THREE.TorusGeometry(1.92, 0.014, 16, 160),
      new THREE.MeshBasicMaterial({ color: 0x1fe38a, transparent: true, opacity: 0.45 })
    );
    ring2.rotation.x = 0.55;
    group.add(ring2);

    const ring3 = new THREE.Mesh(
      new THREE.TorusGeometry(2.28, 0.01, 16, 160),
      new THREE.MeshBasicMaterial({ color: 0x22d3ee, transparent: true, opacity: 0.30 })
    );
    ring3.rotation.y = 0.65;
    group.add(ring3);

    // 900 Star/Audio Particles
    const pCount = 900;
    const pPos = new Float32Array(pCount * 3);
    for (let i = 0; i < pCount; i++) {
      pPos[i * 3] = (Math.random() - 0.5) * 14;
      pPos[i * 3 + 1] = (Math.random() - 0.5) * 10;
      pPos[i * 3 + 2] = (Math.random() - 0.5) * 8;
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
    const pMat = new THREE.PointsMaterial({ color: 0xffffff, size: 0.028, transparent: true, opacity: 0.45 });
    const points = new THREE.Points(pGeo, pMat);
    scene.add(points);

    let t = 0;
    function renderLoop() {
      requestAnimationFrame(renderLoop);
      t += 0.008;

      if (isAudioPlaying && analyser && freqData) {
        analyser.getByteFrequencyData(freqData);
        bassEnergy = (freqData[0] + freqData[1] + freqData[2]) / (3 * 255);
      } else {
        bassEnergy = 0.14 + 0.08 * Math.sin(t * 3.0);
      }

      const targetX = (mx / window.innerWidth - 0.5) * 0.55;
      const targetY = (my / window.innerHeight - 0.5) * -0.45;
      group.rotation.y += (targetX - group.rotation.y) * 0.05;
      group.rotation.x += (targetY + 0.35 - group.rotation.x) * 0.05;
      group.rotation.z += 0.003 + bassEnergy * 0.012;

      const s = 1.0 + bassEnergy * 0.18;
      ringMain.scale.set(s, s, s);
      ring2.rotation.z -= 0.006;
      ring3.rotation.x += 0.004;
      points.rotation.y = t * 0.08;

      renderer.render(scene, camera);
    }
    renderLoop();

    window.addEventListener('resize', () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });
  }

  // 5. Interactive Deck & VU Meter
  const vuEl = document.getElementById('demoVu');
  const vuCols = [];
  if (vuEl) {
    for (let i = 0; i < 24; i++) {
      const c = document.createElement('div');
      c.className = 'vu-col';
      vuEl.appendChild(c);
      vuCols.push(c);
    }
  }
  let vuTick = 0;
  setInterval(() => {
    vuTick += 0.32;
    const cf = crossfaderVal / 100.0;
    vuCols.forEach((col, i) => {
      let val = 0.15 + Math.abs(Math.sin(vuTick + i * 0.42)) * 0.55;
      if (isAudioPlaying && freqData) {
        val = Math.max(0.12, (freqData[i % freqData.length] || 0) / 255.0);
      }
      col.style.height = Math.max(4, Math.round(val * 34)) + 'px';
      col.style.background = val > 0.8 ? '#ff5e1a' : (cf > 0.55 ? '#ff5e1a' : '#1fe38a');
    });
  }, 85);

  window.setDemoFx = (fx, btn) => {
    currentFx = fx;
    document.querySelectorAll('.fx-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    window.updateDeckUi();
  };

  window.updateDeckUi = () => {
    crossfaderVal = Number(document.getElementById('demoXfader')?.value || 0);
    const boxA = document.getElementById('deckUnitA');
    const boxB = document.getElementById('deckUnitB');
    const st = document.getElementById('deckStatusTxt');
    const bTag = document.getElementById('deckBTag');
    if (boxA) boxA.classList.toggle('on-a', crossfaderVal < 85);
    if (boxB) boxB.classList.toggle('on-b', crossfaderVal > 15);
    if (bTag) {
      bTag.textContent = crossfaderVal > 15 ? 'ON AIR' : 'CUE';
      bTag.style.color = crossfaderVal > 15 ? '#ff5e1a' : '#8b95a7';
    }
    const fx = currentFx === 'clean' ? '' : ` • ${currentFx.toUpperCase()}`;
    if (st) {
      st.textContent = (crossfaderVal > 15 && crossfaderVal < 85) ? DYN[lang].mixing + fx : (crossfaderVal >= 85 ? DYN[lang].chB : DYN[lang].chA) + fx;
      st.style.color = crossfaderVal > 15 ? '#ff5e1a' : '#1fe38a';
    }
  };

  // 6. OS Switcher & geliştirici sekmeleri
  const CMDS = {
    mac: 'git clone https://github.com/Soundpad-Studio/soundpad-studio.git ~/soundpad && cd ~/soundpad && ./install_macos.sh',
    win: 'git clone https://github.com/Soundpad-Studio/soundpad-studio.git && cd soundpad-studio && install_windows.bat',
    linux: 'git clone https://github.com/Soundpad-Studio/soundpad-studio.git && cd soundpad-studio && ./install_linux.sh'
  };
  window.setInstallOs = (os) => {
    document.querySelectorAll('.os-pill').forEach((b) => b.classList.toggle('active', b.dataset.os === os));
    const el = document.getElementById('installCmdCode');
    if (el) el.textContent = CMDS[os];
  };
  // İndir düğmesi kurulum komutuna gider: DMG'de ses motoru yok. Burada yalnız doğru sistem seçilir.
  const ua = navigator.userAgent;
  const os = /iPhone|iPad|Android/.test(ua) || navigator.maxTouchPoints > 1 && /Macintosh/.test(ua) ? '' : /Macintosh/.test(ua) ? 'mac' : /Windows/.test(ua) ? 'win' : /Linux/.test(ua) ? 'linux' : '';
  if (os) window.setInstallOs(os);

  window.copyCmd = (btn) => {
    const txt = document.getElementById('installCmdCode')?.textContent || '';
    navigator.clipboard.writeText(txt);
    btn.textContent = DYN[lang].copied;
    setTimeout(() => { btn.textContent = label(btn.dataset.i18n); }, 1500);
  };

  const DEV_TABS = {
    rest: {
      titleEn: 'Local HTTP REST API (127.0.0.1:18492)',
      titleTr: 'Yerel HTTP REST API (127.0.0.1:18492)',
      descEn: 'Control decks, mic FX presets, soundboard clips, Smart Mix, and 3D video export from Stream Deck, TouchPortal, or your own scripts using the <code>X-Studio-Token</code> header. The token is created on first launch in <code>~/.byk1lla_api_token</code>.',
      descTr: 'Stream Deck, TouchPortal veya kendi scriptlerinle Deck, Mikrofon FX, Soundboard, Akıllı Mix ve 3D video dışa aktarımını <code>X-Studio-Token</code> başlığıyla kontrol et. Token ilk açılışta <code>~/.byk1lla_api_token</code> dosyasına yazılır.',
      code: document.getElementById('devTabCode').textContent
    },
    obs: {
      titleEn: 'OBS / SIGIL Browser Source Overlay',
      titleTr: 'OBS / SIGIL Browser Source Overlay',
      descEn: 'Design your layout visually in the Streamer Elements tab and paste the generated Browser Source URL into OBS Studio or SIGIL. Supports Now Playing, Mic FX badge, Soundpad alerts, and Visualizer.',
      descTr: 'Streamer Elements sekmesinden yerleşimi sürükle-bırak ile ayarla, üretilen Browser Source URL’sini OBS Studio veya SIGIL içine yapıştır.',
      code: `# OBS / SIGIL Browser Source URL\nhttp://127.0.0.1:18492/overlay?x=22&y=82&theme=glass&accent=auto&scale=1.0&vinyl=1&spec=1&fx=1&pad=1&vis=1\n\n# Supported URL Parameters:\n# theme  : glass | neon | gradient | dots | stripes | solid\n# font   : system | mono | rounded | serif\n# accent : auto | green | purple | cyan | rose | amber | white\n# fx,pad,vis : 1 (enabled) | 0 (hidden)`
    },
    sheekbot: {
      titleEn: 'SheekBot Live SSE Chat Triggers',
      titleTr: 'SheekBot Canlı SSE Chat Tetikleyicileri',
      descEn: 'Connect Twitch, Kick, or YouTube channel-point rewards and chat commands (!pad, !fx) over outbound HTTPS SSE—no router port forwarding required. Supports Last-Event-ID replay. Get a token at <a href="https://sheekbot.com" target="_blank" rel="noopener" style="color:var(--orange);">SheekBot</a>.',
      descTr: 'Twitch, Kick veya YouTube kanal puanı ödüllerini ve chat komutlarını (!pad, !fx) port açmadan giden HTTPS SSE üzerinden bağla. Last-Event-ID ile kaçan tetiklemeleri yakalar. Token için: <a href="https://sheekbot.com" target="_blank" rel="noopener" style="color:var(--orange);">SheekBot</a>.',
      code: `# SheekBot App Stream Endpoint\nGET https://sheekbot.com/api/app/v1/stream\nAuthorization: Bearer sbk_<43_CHAR_TOKEN>\nLast-Event-ID: <OPTIONAL_EVENT_ID>\n\n# Example Chat / Reward Triggers:\n!pad airhorn        -> Plays local or imported sheekbot_airhorn.mp3\n!fx autotune        -> Applies temporary Auto-Tune FX to mic\n!fx darth_vader     -> Applies Darth Vader FX for configured duration`
    },
    spotify: {
      titleEn: 'Spotify Developer App Integration',
      titleTr: 'Spotify Developer App Entegrasyonu',
      descEn: 'Search tracks, browse Liked Songs & full playlists (with 100+ pagination), or follow external Spotify playback (live_follow) using your own Spotify Developer Client ID.',
      descTr: 'Kendi Spotify Developer Client ID bilginle parça ara, Beğenilen Şarkılar ve playlistleri aç veya harici Spotify çalmayı canlı takip et (live_follow).',
      code: `# 1. Create an app at https://developer.spotify.com/dashboard\n# 2. Add this exact Redirect URI:\nhttp://127.0.0.1:8888/callback\n\n# 3. Paste Client ID & Client Secret in:\nStudio Settings -> Integrations -> Spotify API`
    }
  };
  let curDevTab = 'rest';
  window.setDevTab = (tab, btn) => {
    curDevTab = tab;
    document.querySelectorAll('.dev-tab').forEach((b) => b.classList.remove('active'));
    if (btn) btn.classList.add('active');
    const item = DEV_TABS[tab] || DEV_TABS.rest;
    const tEl = document.getElementById('devTabTitle');
    const dEl = document.getElementById('devTabDesc');
    const cEl = document.getElementById('devTabCode');
    if (tEl) tEl.textContent = lang === 'tr' ? item.titleTr : item.titleEn;
    if (dEl) dEl.innerHTML = lang === 'tr' ? item.descTr : item.descEn;
    if (cEl) cEl.textContent = item.code;
  };
  window.copyDevCode = (btn) => {
    const txt = document.getElementById('devTabCode')?.textContent || '';
    navigator.clipboard.writeText(txt);
    btn.textContent = DYN[lang].copied;
    setTimeout(() => { btn.textContent = label(btn.dataset.i18n); }, 1500);
  };
  if (lang === 'tr') applyLang();

  // 7. GSAP Preloader + Hero Split Reveal + ScrollTrigger
  if (typeof gsap !== 'undefined') {
    if (typeof ScrollTrigger !== 'undefined') gsap.registerPlugin(ScrollTrigger);

    const pre = document.querySelector('.preloader');
    const countEl = document.querySelector('.pre-count');
    const barEl = document.querySelector('.pre-bar');
    const counter = { val: 0 };

    const tl = gsap.timeline();
    tl.to(counter, {
      val: 100, duration: 1.05, ease: 'power2.out',
      onUpdate: () => {
        const v = Math.round(counter.val);
        if (countEl) countEl.textContent = String(v).padStart(2, '0') + '%';
        if (barEl) barEl.style.width = v + '%';
      }
    })
    .to(pre, { yPercent: -100, duration: 0.75, ease: 'power4.inOut', onComplete: () => { if (pre) pre.style.display = 'none'; } })
    .to('.hero-title .word', { y: '0%', duration: 0.85, stagger: 0.08, ease: 'power4.out' }, '-=0.35')
    .from('.hero-sub, .hero-cta, .deck-stage', { opacity: 0, y: 24, duration: 0.7, stagger: 0.1, ease: 'power3.out' }, '-=0.5');

    // Infinite Kinetic Marquee
    gsap.to('.marquee-track', { xPercent: -50, repeat: -1, duration: 22, ease: 'none' });

    // Bento & Screenshot Scroll Reveals
    gsap.utils.toArray('.b-card, .shot-card, .install-panel, .guide-card, .dev-shell, .legal-card').forEach((card) => {
      gsap.from(card, {
        opacity: 0, y: 36, duration: 0.75, ease: 'power3.out',
        scrollTrigger: { trigger: card, start: 'top 88%', once: true }
      });
    });
  }
})();
