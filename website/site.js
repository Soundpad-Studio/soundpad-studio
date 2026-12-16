/* Her sayfanın ortak tabanı: hareketli arka plan, üst menü, açılır bölümler, görüntü büyütme, beliriş animasyonları. */
const siteBg = window.siteBg = { bands: new Float32Array(16), playing: false };
(() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const phone = matchMedia('(max-width: 760px)');
  const body = document.body;
  const tr = () => document.documentElement.lang === 'tr';
  const ease = 'cubic-bezier(.2,.8,.2,1)';

  // 1. Arka plan: plağın olukları kaydırdıkça ses dalgasına açılır. Çizgiler gerçek geometri, hareket GPU'da.
  // x, y: konum, s: ölçek, hue: 0 karışık / 1 yeşil (Deck A) / 2 turuncu (Deck B), m: 0 plak, 1 dalga
  const SCENES = {
    home: { discs: [{ x: 1.75, y: 0.05, s: 1, hue: 0 }], m: [0, 1] },
    dj: { discs: [{ x: 0.2, y: -0.9, s: 0.72, hue: 1 }, { x: 2.5, y: 0.6, s: 0.72, hue: 2 }], m: [0, 0.12] },
    mic: { discs: [{ x: 0, y: -0.1, s: 1, hue: 0 }], m: [1, 1] },
    music: { discs: [{ x: 1.5, y: 0, s: 1.1, hue: 0 }], m: [0.35, 1] },
    video: { discs: [{ x: 1.9, y: 0, s: 1.25, hue: 2 }], m: [0, 0.2] },
    stream: { discs: [{ x: 1.8, y: 0, s: 0.95, hue: 1 }], m: [0.1, 1] },
    calm: { discs: [{ x: 0, y: 0.2, s: 1.1, hue: 0 }], m: [1, 1], dim: 0.6 },
  };
  const VS = `
    attribute vec2 p;
    uniform float t, m, hue, dim, asp;
    uniform vec2 tilt, light;
    uniform vec3 at;
    uniform float bands[16];
    varying vec4 c;
    float band(float u) {
      float f = abs(fract(u) * 2.0 - 1.0) * 14.99;
      int i = int(f);
      return mix(bands[i], bands[i + 1], fract(f));
    }
    void main() {
      vec3 q; float a;
      vec3 green = vec3(.12, .89, .54), cyan = vec3(.13, .83, .93), orange = vec3(1., .37, .10);
      if (p.y > 1.5) {                       // toz zerreleri
        float k = p.x * 97.0;
        q = vec3(fract(sin(k) * 437.5) * 12. - 6., fract(sin(k * 1.7) * 951.1 + t * .012) * 7. - 3.5, fract(sin(k * 2.3) * 173.3) * 4. - 2.);
        c = vec4(vec3(.85), (.25 + .25 * sin(t + k)) * dim);
        gl_PointSize = 1.5 + 1.5 * fract(k);
      } else {
        float th = p.x * 6.2831853, b = band(p.x);
        float n = sin(th * 3. + t * .9 + p.y * 5.) * .5 + sin(th * 7. - t * 1.3 + p.y * 9.) * .3 + sin(th * 13. + t * 1.9 - p.y * 14.) * .2;
        float spin = th + t * .22, R = mix(.5, 2.15, p.y);
        vec3 disc = vec3(cos(spin) * R, sin(spin) * R, (n * .035 + b * .34) * smoothstep(.08, .4, p.y));
        float x = (p.x - .5) * 11.;
        float env = exp(-x * x * .09);
        vec3 wave = vec3(x, (p.y - .5) * 2.6 + (n * .3 + b * 1.1) * env * (1.1 - p.y * .5), n * .5);
        float mm = smoothstep(0., 1., clamp(m * 1.35 - p.y * .35, 0., 1.));   // dış oluk en son açılır
        q = mix(disc, wave, mm) * at.z;
        // Işık plağın üstünde sabit durur, plak altında döner
        float sheen = pow(abs(cos(spin - light.x)), 22.) * (1. - mm);
        float gap = mix(step(.14, fract(p.y * 5. + .07)) * .8 + .2, 1., mm);   // parça araları
        vec3 col = mix(mix(orange, green, smoothstep(.02, .3, p.y)), cyan, smoothstep(.45, 1., p.y));
        if (hue > .5) col = mix(hue < 1.5 ? green : orange, vec3(1.), .12 * p.y);
        a = (.24 + .8 * sheen + .7 * b + step(p.y, .03) * .6) * gap;
        a *= mix(1., .25 + env * 1.1, mm);
        c = vec4(mix(col, vec3(1.), sheen * .45), a * dim);
      }
      float cx = cos(tilt.x * (1. - m * .7)), sx = sin(tilt.x * (1. - m * .7)), cy = cos(tilt.y), sy = sin(tilt.y);
      q = vec3(q.x, q.y * cx - q.z * sx, q.y * sx + q.z * cx);
      q = vec3(q.x * cy + q.z * sy, q.y, q.z * cy - q.x * sy);
      q.xy += at.xy;
      gl_Position = vec4(q.x * 2.1 / asp, q.y * 2.1, 0., 5.4 - q.z);
    }`;
  const FS = 'precision mediump float; varying vec4 c; void main() { gl_FragColor = vec4(c.rgb * c.a, c.a); }';

  function background() {
    const canvas = document.getElementById('webglBg');
    const gl = canvas.getContext('webgl', { antialias: true, alpha: true, powerPreference: 'low-power' });
    if (!gl) return;  // WebGL yoksa düz koyu zemin kalır
    const prog = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, FS]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { console.error('Arka plan:', gl.getShaderInfoLog(s)); return; }
      gl.attachShader(prog, s);
    }
    gl.linkProgram(prog);
    gl.useProgram(prog);
    const u = (n) => gl.getUniformLocation(prog, n);
    const U = { t: u('t'), m: u('m'), hue: u('hue'), dim: u('dim'), asp: u('asp'), tilt: u('tilt'), light: u('light'), at: u('at'), bands: u('bands') };

    const small = phone.matches, rings = small ? 30 : 58, seg = small ? 160 : 260, dust = small ? 60 : 220;
    const pts = [];
    for (let r = 0; r < rings; r++) for (let i = 0; i <= seg; i++) pts.push(i / seg, r / (rings - 1));
    for (let i = 0; i < dust; i++) pts.push(i / dust + 0.01, 2);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(pts), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'p');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);

    const scene = SCENES[body.dataset.bg] || SCENES.calm;
    const show = new Float32Array(16);
    let px = 0, py = 0, tx = 0, ty = 0, m = scene.m[0], dim = 0, last = 0, time = 20, raf = 0;
    addEventListener('pointermove', (e) => { px = e.clientX / innerWidth - 0.5; py = e.clientY / innerHeight - 0.5; }, { passive: true });

    function size() {
      const d = Math.min(devicePixelRatio || 1, small ? 1.25 : 1.75);
      canvas.width = innerWidth * d;
      canvas.height = innerHeight * d;
      gl.viewport(0, 0, canvas.width, canvas.height);
      if (still.matches) draw();
    }
    function draw() {
      const scrolled = Math.min(1, scrollY / (innerHeight * 1.1)), asp = innerWidth / innerHeight, k = still.matches ? 1 : 0.07;
      tx += (px - tx) * 0.05;
      ty += (py - ty) * 0.05;
      m += (scene.m[0] + (scene.m[1] - scene.m[0]) * scrolled - m) * k;
      // Metnin arkasında kısılır: açılışta parlak, içerikte sönük
      dim += ((scene.dim || 1 - 0.55 * scrolled) * (small ? 0.6 : 1) - dim) * k;
      for (let i = 0; i < 16; i++) {
        const idle = 0.07 + 0.07 * Math.sin(time * 1.7 + i * 0.9) * Math.sin(time * 0.6 + i * 0.35);
        const beat = siteBg.playing ? 0.22 * Math.abs(Math.sin(time * 3.1 + i * 1.3)) : 0;
        show[i] += (Math.max(idle + beat, siteBg.bands[i] * 0.8) - show[i]) * 0.2;
      }
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform1f(U.t, time);
      gl.uniform1f(U.m, m);
      gl.uniform1f(U.asp, asp);
      gl.uniform1fv(U.bands, show);
      gl.uniform2f(U.tilt, -0.85 - ty * 0.35 + scrolled * 0.25, tx * 0.55);
      gl.uniform2f(U.light, 0.9 + tx * 1.6, 0);
      scene.discs.forEach((d, n) => {
        const flat = 1 - m;  // dalga ekranı ortalar, plak kendi yerinde durur
        gl.uniform3f(U.at, small ? 0 : d.x * flat * Math.min(1, asp / 1.7), small ? 0.5 + d.y * 0.6 : d.y * flat, d.s * (small ? 0.62 : 1));
        gl.uniform1f(U.hue, d.hue);
        // İki deck varsa kaydırdıkça A kısılır, B açılır
        gl.uniform1f(U.dim, dim * (scene.discs.length < 2 ? 1 : n ? 0.45 + 0.55 * scrolled : 1 - 0.45 * scrolled));
        for (let r = 0; r < rings; r++) gl.drawArrays(gl.LINE_STRIP, r * (seg + 1), seg + 1);
      });
      gl.uniform3f(U.at, 0, 0, 1);
      gl.uniform1f(U.dim, dim);
      gl.drawArrays(gl.POINTS, rings * (seg + 1), dust);
    }
    function loop(now) {
      raf = requestAnimationFrame(loop);
      if (small && now - last < 32) return;  // telefonda saniyede 30 kare
      time += Math.min(0.05, (now - last) / 1000);
      last = now;
      draw();
    }
    function run() {
      cancelAnimationFrame(raf);
      if (still.matches) draw();
      else if (!document.hidden) raf = requestAnimationFrame(loop);
    }
    canvas.addEventListener('webglcontextlost', () => cancelAnimationFrame(raf));
    addEventListener('resize', size);
    document.addEventListener('visibilitychange', run);
    still.addEventListener('change', run);
    size();
    run();
  }
  background();

  // 2. Açılıp kapanma: <details> ve katlanan bölümler aynı yükseklik animasyonunu kullanır
  function slide(el, set, open) {
    const from = el.getBoundingClientRect().height;
    el.getAnimations().forEach((a) => a.cancel());
    set(open);
    if (still.matches) return;
    const to = el.getBoundingClientRect().height;
    if (!open) set(true);  // kapanırken içerik animasyon bitene kadar görünür
    el.style.overflow = 'hidden';
    el.animate({ height: [`${from}px`, `${to}px`] }, { duration: 300, easing: ease }).onfinish = () => {
      if (!open) set(false);
      el.style.overflow = '';
    };
  }
  document.querySelectorAll('details.fold').forEach((d) => {
    let open = d.open;
    d.addEventListener('toggle', () => { if (!d.getAnimations().length) open = d.open; });
    d.firstElementChild.addEventListener('click', (e) => {
      e.preventDefault();
      open = !open;
      slide(d, (v) => { d.open = v; }, open);
    });
  });

  const folds = [];
  function foldable(sec, head, open) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'fold-btn';
    btn.append(...head.childNodes);
    head.append(btn);
    sec.classList.add('folds');
    const set = (v) => { sec.classList.toggle('shut', !v); };
    const go = (v, now) => {
      btn.setAttribute('aria-expanded', String(v));
      if (now) set(v); else slide(sec, set, v);
    };
    btn.addEventListener('click', () => go(btn.getAttribute('aria-expanded') !== 'true'));
    go(open, true);
    folds.push({ sec, go });
  }
  // Dokümanlar düz metin: her h2, sonraki h2'ye kadar katlanan bir bölüm olur
  const article = document.querySelector('.doc-article');
  if (article) {
    const log = location.pathname.includes('changelog');
    article.querySelectorAll(':scope > h2').forEach((h, i) => {
      const sec = document.createElement('section');
      h.before(sec);
      let n = h;
      do { const next = n.nextElementSibling; if (n.tagName === 'HR') n.remove(); else sec.append(n); n = next; } while (n && n.tagName !== 'H2');
      foldable(sec, h, !log || i === 0);  // yama notlarında yalnız son sürüm açık
    });
    const all = document.querySelector('.fold-all');
    if (all && folds.length > 1) {
      let open = !log;
      const paint = () => { all.textContent = open ? (tr() ? 'Hepsini kapat' : 'Collapse all') : (tr() ? 'Hepsini aç' : 'Expand all'); };
      all.hidden = false;
      all.addEventListener('click', () => { open = !open; folds.forEach((f) => f.go(open, true)); paint(); });
      paint();
    }
  }
  document.querySelectorAll('.f-sec').forEach((sec) => {
    const h = sec.querySelector('h2');
    if (h && h.parentElement.childElementCount + h.parentElement.parentElement.childElementCount > 2) foldable(sec, h, true);
  });
  // Bağlantı kapalı bir bölüme gidiyorsa önce onu aç
  function reveal() {
    const target = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!target) return;
    const f = folds.find((x) => x.sec.contains(target));
    if (f) f.go(true, true);
    target.scrollIntoView();
  }
  addEventListener('hashchange', reveal);
  if (location.hash) reveal();

  // 3. Üst menü
  const top = document.querySelector('.top');
  const menuBtn = top.querySelector('.menu-btn');
  const drops = [...top.querySelectorAll('details')];
  const closeMenu = () => { top.classList.remove('open'); menuBtn.setAttribute('aria-expanded', 'false'); drops.forEach((d) => { d.open = false; }); };
  menuBtn.addEventListener('click', () => { const open = !top.classList.contains('open'); closeMenu(); top.classList.toggle('open', open); menuBtn.setAttribute('aria-expanded', String(open)); });
  document.addEventListener('click', (e) => { if (!top.contains(e.target) || e.target.closest('.top-nav a')) closeMenu(); });
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    const back = drops.find((d) => d.open)?.firstElementChild || (top.classList.contains('open') && menuBtn);
    closeMenu();
    if (back) (back.offsetParent ? back : menuBtn).focus();
  });
  const side = document.querySelector('details.docs-sidebar');
  if (side && matchMedia('(max-width: 900px)').matches) side.open = false;

  // 4. Ekran görüntüsüne basınca büyür
  const shots = document.querySelectorAll('.shot-card img, .f-shot.ui img');
  if (shots.length) {
    const box = document.createElement('dialog');
    box.className = 'zoom';
    box.innerHTML = '<button type="button" class="zoom-x" autofocus><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3l10 10M13 3L3 13"/></svg></button><div class="zoom-in"><img alt=""></div>';
    body.append(box);
    const big = box.querySelector('img');
    box.addEventListener('click', (e) => { if (e.target !== big) box.close(); });
    shots.forEach((img) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'zoom-btn';
      b.setAttribute('aria-label', (tr() ? 'Büyüt: ' : 'Enlarge: ') + img.alt);
      img.before(b);
      b.append(img);
      b.addEventListener('click', () => {
        big.src = img.currentSrc || img.src;
        big.alt = img.alt;
        box.querySelector('.zoom-x').setAttribute('aria-label', tr() ? 'Kapat' : 'Close');
        box.showModal();
        if (!still.matches) {
          const a = img.getBoundingClientRect(), z = big.getBoundingClientRect();
          if (z.width) big.animate([{ transformOrigin: '0 0', transform: `translate(${a.left - z.left}px,${a.top - z.top}px) scale(${a.width / z.width})` }, { transformOrigin: '0 0', transform: 'none' }], { duration: 380, easing: ease });
        }
      });
    });
  }

  // 5. Belirişler: yalnız ilk ekranın altında kalanlar gizlenir, her tür kendine uygun biçimde gelir
  if (!still.matches && 'IntersectionObserver' in window) {
    const seen = new IntersectionObserver((list) => list.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add('in');
      seen.unobserve(e.target);
    }), { rootMargin: '0px 0px -8% 0px' });
    const kinds = { 'rv-shot': '.f-shot, .shot-card, .vinyl-demo video', 'rv-line': '.f-curve', 'rv-row': '.f-steps li, .fx-item, .b-card, .guide-card, .legal-card, .cmp-table tbody tr, .f-table tbody tr, .f-route li, .f-route .hub, .q-list details', 'rv-head': '.sec-title' };
    for (const [cls, sel] of Object.entries(kinds)) {
      document.querySelectorAll(sel).forEach((el) => {
        if (el.getBoundingClientRect().top < innerHeight) return;
        el.classList.add(cls);
        el.style.setProperty('--i', Math.min(5, [...el.parentElement.children].indexOf(el)));
        seen.observe(el);
      });
    }
    document.querySelectorAll('.f-curve path[stroke-width]').forEach((p) => p.setAttribute('pathLength', '1'));
    // Düğmeler imlece doğru hafifçe çekilir
    if (matchMedia('(pointer: fine)').matches) document.querySelectorAll('.mag-btn').forEach((b) => {
      b.addEventListener('pointermove', (e) => { const r = b.getBoundingClientRect(); b.style.translate = `${(e.clientX - r.left - r.width / 2) * 0.15}px ${(e.clientY - r.top - r.height / 2) * 0.15}px`; });
      b.addEventListener('pointerleave', () => { b.style.translate = ''; });
    });
  }

  // 6. Sayfa değişirken perde yükselir; yeni sayfa açılınca yukarı çıkar (base'teki betik)
  const pageLink = (e) => {
    const a = e.target.closest?.('a[href]');
    if (!a || a.target || a.hasAttribute('download') || a.origin !== location.origin || (a.pathname === location.pathname && a.search === location.search)) return null;
    return a;
  };
  document.addEventListener('pointerover', (e) => {  // perde kalkana kadar sayfa hazır olsun
    const a = pageLink(e);
    if (!a || a.dataset.ready) return;
    a.dataset.ready = '1';
    const l = document.createElement('link');
    l.rel = 'prefetch';
    l.href = a.href;
    document.head.append(l);
  });
  document.addEventListener('click', (e) => {
    const a = pageLink(e);
    if (!a || still.matches || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    try { sessionStorage.sp_wipe = 1; } catch (_) { /* depolama kapalı: yeni sayfa perdesiz açılır */ }
    const root = document.documentElement;
    root.classList.remove('boot', 'wipe-in');
    root.classList.add('wipe-out');
    setTimeout(() => { location.href = a.href; }, 540);
  });
  addEventListener('pageshow', (e) => { if (e.persisted) document.documentElement.classList.remove('wipe-out', 'wipe-in'); });

  // 7. Dokümanlar ve dil
  window.filterDocs = (q) => document.querySelectorAll('.doc-nav-link').forEach((a) => { a.hidden = !a.textContent.toLowerCase().includes(q.toLowerCase()); });
  window.copyCodeBlock = async (btn) => {
    const label = btn.textContent;
    try {
      await navigator.clipboard.writeText(btn.parentElement.querySelector('code').textContent);
      btn.textContent = tr() ? 'KOPYALANDI ✓' : 'COPIED ✓';
    } catch (err) {
      console.error('Kopyalanamadı:', err);
      btn.textContent = tr() ? 'KOPYALANAMADI' : 'COPY FAILED';
    }
    setTimeout(() => { btn.textContent = label; }, 1500);
  };
  if (body.classList.contains('feat')) {
    try { localStorage.setItem('sp_site_lang', document.documentElement.lang); } catch (_) { /* depolama kapalı: ana sayfa İngilizce açılır */ }
  }
})();
