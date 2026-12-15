/* Önce / sonra oynatıcı: iki kayıt birlikte çalar, şalter yalnız hangisinin duyulacağını değiştirir. */
(() => {
  const bar = document.querySelector('.ab');
  if (!bar) return;
  const base = document.currentScript.dataset.demos;
  const dry = new Audio(), wet = new Audio();
  const name = bar.querySelector('.ab-name'), prog = bar.querySelector('.ab-prog');
  const [before, after] = bar.querySelectorAll('.ab-switch button');
  let current = null;

  function listen(processed) {
    dry.muted = processed;
    wet.muted = !processed;
    before.setAttribute('aria-pressed', String(!processed));
    after.setAttribute('aria-pressed', String(processed));
  }
  function stop() {
    dry.pause();
    wet.pause();
    if (current) current.setAttribute('aria-pressed', 'false');
    current = null;
    siteBg.playing = false;
    bar.classList.remove('on');
  }
  async function play(btn) {
    stop();
    current = btn;
    btn.setAttribute('aria-pressed', 'true');
    name.textContent = btn.dataset.name;
    dry.src = `${base}/${btn.dataset.dry}.mp3`;
    wet.src = `${base}/${btn.dataset.fx}.mp3`;
    listen(true);
    bar.classList.add('on');
    siteBg.playing = true;
    try {
      await Promise.all([dry.play(), wet.play()]);
      if (current === btn) dry.currentTime = wet.currentTime;
    } catch (err) {
      if (current !== btn) return;  // bu sırada başka efekte basıldı
      console.error('Demo çalınamadı:', err);
      stop();
    }
  }
  document.querySelectorAll('.fx-play').forEach((btn) => btn.addEventListener('click', () => (btn === current ? stop() : play(btn))));
  before.addEventListener('click', () => listen(false));
  after.addEventListener('click', () => listen(true));
  bar.querySelector('.ab-stop').addEventListener('click', stop);
  wet.addEventListener('ended', stop);
  wet.addEventListener('timeupdate', () => { prog.style.transform = `scaleX(${wet.duration ? wet.currentTime / wet.duration : 0})`; });
})();
