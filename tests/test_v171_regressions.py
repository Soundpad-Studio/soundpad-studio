"""v1.7.1'de düzeltilen hataların regresyon testleri."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from unittest import mock

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import engine_server as eng
import ensure_deps
import launcher

APOSTROPHE = "Don't Stop Me Now"
EVIL = """x' onmouseover='pwn()' y="><img src=x onerror=pwn()>"""

# Sayfanın kendi script'ini sahte bir DOM'da çalıştırır; çizilen HTML'i ve
# simüle edilen olayların motora gönderdiği istekleri JSON olarak basar.
NODE_HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const {html, states} = JSON.parse(fs.readFileSync(0, 'utf8'));
const src = fs.readFileSync(html, 'utf8');
const script = src.slice(src.indexOf('<script>') + 8, src.lastIndexOf('</script>'));
const els = {}, calls = [];
function mk() {
  const own = {style: {setProperty() {}}, dataset: {}, value: '', textContent: '', innerHTML: '', checked: false, handlers: {},
    classList: {add() {}, remove() {}, toggle() {}, contains: () => false},
    addEventListener(t, f) { own.handlers[t] = f; }};
  return new Proxy(own, {get: (t, k) => k in t ? t[k] : () => mk()});
}
const byId = id => els[id] || (els[id] = mk());
const win = {addEventListener() {}, innerWidth: 1000, innerHeight: 800, location: {origin: 'http://x', search: ''}, open() {}};
const asked = [];
const ctx = {window: win, confirm: m => { asked.push(m); return asked.length > 1; }, console, URLSearchParams, setTimeout: () => 0, setInterval: () => 0, clearTimeout() {}, btoa,
  navigator: {}, localStorage: {getItem: () => null, setItem() {}}, location: win.location, requestAnimationFrame() {},
  document: {getElementById: byId, querySelectorAll: () => [], querySelector: mk, addEventListener() {}, createElement: mk,
             documentElement: mk(), body: mk(), activeElement: null},
  fetch: async (u, o) => { if (o && o.body) calls.push([u, JSON.parse(o.body)]); return {ok: false, json: async () => ({})}; }};
vm.createContext(ctx);
vm.runInContext(script, ctx);
const fire = (grid, type, act, extra) => {
  const h = byId(grid).handlers[type];
  if (!h) return;
  const t = Object.assign({dataset: {act}, closest: s => s === '[data-index]' ? {dataset: {index: '0'}}
    : act && (s === '[data-act]' || s === `[data-act="${act}"]`) ? {dataset: {act}} : null}, extra);
  h({target: t, key: 'Enter', preventDefault() {}, stopPropagation() {}, clientX: 0, clientY: 0});
};
const out = {};
for (const [name, st] of Object.entries(states)) {
  ctx.__st = st;
  if (name === 'rename') vm.runInContext('editingClipName = __st.sounds[0]', ctx);
  vm.runInContext('state = __st; renderAll(__st)', ctx);
  if (name === 'tracks') out.warn = byId('configWarn').textContent;
  out[name] = ['musicListGrid', 'soundsGrid', 'selOut', 'selMic'].map(i => byId(i).innerHTML).join('\n');
  if (name === 'rename') { byId('renameInput').value = 'yeni'; fire('soundsGrid', 'keydown', undefined, {id: 'renameInput'}); }
  else { fire('musicListGrid', 'click'); fire('soundsGrid', 'click', 'play'); }
}
fire('soundsGrid', 'click', 'delete');  // ilk soruya hayır, ikinciye evet
const afterNo = calls.filter(c => c[0] === '/delete').length;
fire('soundsGrid', 'click', 'delete');
console.log(JSON.stringify({out, calls, asked, afterNo}));
"""


class _Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


@unittest.skipUnless(shutil.which("node"), "node bulunamadı")
class WebUiEscapingTests(unittest.TestCase):
    def _run(self, text):
        track = {"id": "1", "title": text, "artist": text, "art": text, "duration": 10, "url": ""}
        dev = [{"index": 0, "name": text}]
        base = {"devices": {"inputs": dev, "outputs": dev}, "sounds": [text + ".mp3"], "labels": {}, "hotkeys": {text + ".mp3": "<"}}
        states = {
            "tracks": {**base, "config_backup": "config.json.bak-1", "view_mode": "tracks", "search_results": [track], "active_list_title": "t"},
            "playlists": {**base, "view_mode": "playlists", "playlists": [{"id": "p", "name": text, "art": text, "count": 3}]},
            "rename": {**base, "search_results": [track]},
        }
        res = subprocess.run(
            ["node", "-e", NODE_HARNESS], capture_output=True, text=True, encoding="utf-8", timeout=30,
            input=json.dumps({"html": os.path.join(ROOT, "web", "index.html"), "states": states}),
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)

    def test_user_text_cannot_inject_markup(self):
        out = self._run(EVIL)["out"]
        self.assertIn("config.json.bak-1", out.pop("warn"))
        for name, html in out.items():
            p = _Tags()
            p.feed(html)
            self.assertTrue(p.tags)
            for tag, attrs in p.tags:
                for k, v in attrs.items():
                    self.assertFalse(k.startswith("on") and "pwn" in (v or ""), f"{name}: <{tag} {k}={v!r}>")

    def test_apostrophe_titles_stay_clickable(self):
        calls = self._run(APOSTROPHE)["calls"]
        fn = APOSTROPHE + ".mp3"
        for want in (
            ["/play_track", {"id": "1", "title": APOSTROPHE, "artist": APOSTROPHE, "art": APOSTROPHE, "duration": 10, "url": ""}],
            ["/spotify_playlist_tracks", {"id": "p", "name": APOSTROPHE, "art": APOSTROPHE}],
            ["/play", {"filename": fn}],
            ["/rename", {"filename": fn, "label": "yeni"}],
        ):
            self.assertIn(want, calls)

    def test_clip_is_deleted_only_after_confirmation(self):
        res = self._run(APOSTROPHE)
        self.assertEqual(len(res["asked"]), 2)
        self.assertIn(APOSTROPHE, res["asked"][0])
        self.assertEqual(res["afterNo"], 0)
        self.assertEqual([c for c in res["calls"] if c[0] == "/delete"], [["/delete", {"filename": APOSTROPHE + ".mp3"}]])


class EngineRegressionTests(unittest.TestCase):
    def test_shuffle_automix_starts(self):
        tracks = [{"id": str(i), "title": f"T{i}"} for i in range(4)]
        with mock.patch.object(eng, "track_list", tracks), \
                mock.patch.dict(eng.config, {"shuffle_mode": True}), \
                mock.patch.object(eng, "save_config"), \
                mock.patch.object(eng, "_play_track_on_deck") as play, \
                mock.patch.object(eng, "_automix_worker"):
            try:
                self.assertTrue(eng.start_playlist_automix())
                self.assertCountEqual([t["id"] for t in eng.automix_tracks], ["0", "1", "2", "3"])
                play.assert_called_once_with("A", eng.automix_tracks[0])
            finally:
                eng.stop_playlist_automix()

    def test_open_last_video_launches_and_logs_errors(self):
        with tempfile.TemporaryDirectory() as d:
            video = os.path.join(d, "mix.mp4")
            open(video, "wb").close()
            with mock.patch.object(eng, "last_video_path", video), \
                    mock.patch.object(eng, "PLATFORM_NAME", "macos"), \
                    mock.patch.object(eng, "log_engine") as log:
                with mock.patch.object(eng.subprocess, "Popen") as popen:
                    eng.open_last_video_file()
                    popen.assert_called_once_with(["open", video])
                with mock.patch.object(eng.subprocess, "Popen", side_effect=OSError("boom")):
                    eng.open_last_video_file()
                self.assertIn("boom", log.call_args[0][0])

    def test_video_module_imports_with_declared_dependencies(self):
        import mix_video_exporter
        self.assertTrue(callable(mix_video_exporter.render_mix_video))
        with open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8") as f:
            self.assertIn("pillow", f.read().lower())

    def test_version_is_consistent(self):
        for rel in ("SwiftApp/SoundpadStudio.swift", "web/index.html", "website/index.html",
                    "docs/USER_GUIDE.md", "docs/USER_GUIDE.tr.md"):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                found = set(re.findall(r"(?<![\d.@])1\.\d+\.\d+(?![\d.])", re.sub(r' d="[^"]*"', "", f.read())))  # SVG yol sayıları sürüm değil
            self.assertEqual(found, {eng.APP_VERSION}, rel)
        with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
            self.assertIn(f"## v{eng.APP_VERSION} ", f.read())


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg bulunamadı")
class MusicFxExportTests(unittest.TestCase):
    def _export(self, preset):
        """4 sn'lik 440 Hz tonu efektle basar; (ses, en güçlü frekans) döndürür."""
        sr = eng.SAMPLE_RATE
        tone = np.repeat(0.9 * np.sin(2 * np.pi * 440 * np.arange(sr * 4) / sr)[:, None], 2, axis=1)
        with mock.patch.object(eng, "save_config"), mock.patch.dict(eng.config):
            eng.apply_music_preset(preset)
            cfg = dict(eng.config)
        with tempfile.TemporaryDirectory() as d:
            src, dst = os.path.join(d, "src.wav"), os.path.join(d, "out.wav")
            eng.sf.write(src, tone, sr)
            eng._render_music_fx(src, dst, cfg)
            out, _ = eng.sf.read(dst, always_2d=True)
        mono = out[sr // 2:sr * 2].mean(axis=1)
        return out, np.argmax(np.abs(np.fft.rfft(mono * np.hanning(len(mono))))) * sr / len(mono)

    def test_pitch_changes_the_real_speed_and_every_effect_is_applied(self):
        sr, tail = eng.SAMPLE_RATE, 4
        for preset, semi in (("slowed_reverb", -2.5), ("nightcore", 3.5), ("8d_audio", 0.0)):
            out, freq = self._export(preset)
            ratio = 2 ** (semi / 12)
            self.assertAlmostEqual(len(out) / sr, 4 / ratio + tail, delta=0.05, msg=preset)
            self.assertAlmostEqual(freq, 440 * ratio, delta=2, msg=preset)
            self.assertLess(np.abs(out).max(), 0.999, preset)
            self.assertGreater(np.abs(out[int((4 / ratio + 0.1) * sr):]).max(), 0.001, f"{preset}: yankı kuyruğu yok")
        self.assertGreater(np.abs(out[:, 0] - out[:, 1]).max(), 0.1, "8D kanalları ayırmıyor")

    def test_a_failed_download_never_becomes_another_song(self):
        for duration, last in ((120.0, "scsearch1:x"), (0.0, "ytsearch1:x")):
            with mock.patch.object(eng, "_run_tool", side_effect=RuntimeError("HTTP Error 403")) as run, \
                    mock.patch.object(eng.time, "sleep"), mock.patch.object(eng, "log_engine"), tempfile.TemporaryDirectory() as d:
                with self.assertRaisesRegex(RuntimeError, "403"):
                    eng._download_track("x", duration, d)
            cmds = [c.args[0] for c in run.call_args_list]
            self.assertEqual([c[-1] for c in cmds[:3]], ["ytsearch1:x"] * 3)
            self.assertEqual(cmds[-1][-1], last)
            if duration:
                self.assertIn("duration>=112 & duration<=128", cmds[-1][cmds[-1].index("--match-filter") + 1])

    def test_every_preset_has_an_export_name(self):
        with open(os.path.join(ROOT, "web", "index.html"), encoding="utf-8") as f:
            block = f.read().split("const MUSIC_PRESETS", 1)[1].split("];", 1)[0]
        self.assertEqual(set(re.findall(r"id:'(\w+)'", block)) | {"custom"}, set(eng.MUSIC_FX_NAMES))


class MixVideoTurntableTests(unittest.TestCase):
    def test_record_swap_and_needle(self):
        from PIL import Image
        import mix_video_exporter as mve
        table = mve._Turntable(200, 160, 110)
        discs = [table.make_disc(Image.new("RGB", (64, 64), c)) for c in ((250, 0, 0), (0, 0, 250))]

        def label(swap, progress=0.0):  # etiketin mile değmeyen bir noktası
            canvas = Image.new("RGB", (400, 400))
            table.draw(canvas, (34, 211, 138), 0.5, 10.0, discs, [0.0, 0.0], swap, progress)
            return canvas.getpixel((170, 160)), canvas.tobytes()
        (r, _, b), start = label(0.0)
        self.assertGreater(r, b)
        (r, _, b), _ = label(1.0)
        self.assertGreater(b, r)
        self.assertNotEqual(start, label(0.0, 1.0)[1])  # iğne şarkı boyunca içe kayar


class RecordingSafetyTests(unittest.TestCase):
    """İçinde ses olan kayıt hiçbir hatada silinmez."""

    def test_recordings_folder_shows_only_media(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(eng, "RECORDINGS_DIR", d):
            for fn in ("mix_1.wav", "mix_1.mixmeta.json", "mix_1_9x16.mp4", "mix_1_9x16.caption.txt"):
                with open(os.path.join(d, fn), "w", encoding="utf-8") as f:
                    f.write(fn)
            eng._tidy_recordings()
            eng._save_mix_sidecar(os.path.join(d, "mix_2.mp3"))
            self.assertEqual(sorted(x for x in os.listdir(d) if not x.startswith(".")), ["mix_1.wav", "mix_1_9x16.mp4"])
            with open(eng._mix_sidecar_path(os.path.join(d, "mix_1.wav")), encoding="utf-8") as f:
                self.assertEqual(f.read(), "mix_1.mixmeta.json")
            self.assertTrue(os.path.exists(eng._mix_sidecar_path("mix_2.mp3")))

    def _record(self, ffmpeg):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with mock.patch.object(eng, "RECORDINGS_DIR", tmp.name), \
                mock.patch.object(eng, "last_recording_path", ""), \
                mock.patch.object(eng.subprocess, "run", side_effect=ffmpeg):
            eng.start_mix_recording("mp3")
            worker = eng.recording_thread
            for _ in range(20):
                eng.recording_queue.put(np.full((eng.FRAMES, 2), 0.3, dtype="float32"))
            eng.stop_mix_recording()
            worker.join(10)
            return eng.last_recording_path

    def _assert_audio_kept(self, path):
        self.assertTrue(path.endswith(".wav"), path)
        data, _ = eng.sf.read(path)
        self.assertEqual(len(data), 20 * eng.FRAMES)
        self.assertEqual([f for f in os.listdir(os.path.dirname(path)) if f.endswith(".mp3")], [])

    def test_ffmpeg_missing_keeps_wav(self):
        self._assert_audio_kept(self._record(FileNotFoundError(2, "yok", "ffmpeg")))

    def test_ffmpeg_timeout_keeps_wav(self):
        def slow(cmd, **_):
            open(cmd[-1], "wb").close()  # yarım MP3
            raise subprocess.TimeoutExpired("ffmpeg", 120)
        self._assert_audio_kept(self._record(slow))

    def test_ffmpeg_error_exit_keeps_wav(self):
        self._assert_audio_kept(self._record(lambda cmd, **_: subprocess.CompletedProcess(cmd, 1)))

    def test_wav_survives_when_it_cannot_be_renamed(self):
        real = os.replace

        def locked(src, dst):
            if ".tmp_mix_" in src:
                raise PermissionError(13, "kilitli")
            return real(src, dst)
        with mock.patch.object(eng.os, "replace", side_effect=locked):
            self._assert_audio_kept(self._record(FileNotFoundError(2, "yok", "ffmpeg")))


class WebsiteDownloadTests(unittest.TestCase):
    def test_download_button_leads_to_the_install_command(self):
        site = os.path.join(ROOT, "website")
        with open(os.path.join(site, "index.html"), encoding="utf-8") as f:
            html = f.read()
        self.assertRegex(html, r'href="#installPanel"[^>]*data-i18n="ctaDl"')
        panel = html[html.index('id="installPanel"'):]
        self.assertIn('id="installCmdCode"', panel[:3000])
        with open(os.path.join(site, "app.js"), encoding="utf-8") as f:
            self.assertNotIn("api.github.com", f.read())  # motorsuz DMG'ye yönlendiren kod


class WebsiteFeaturePageTests(unittest.TestCase):
    def test_every_page_has_the_current_shared_base(self):
        with mock.patch.object(sys, "path", [os.path.join(ROOT, "website"), *sys.path]):
            import make_base
        for path, page in make_base.pages():
            with self.subTest(page=page), open(path, encoding="utf-8") as f:
                source = f.read()
                self.assertEqual(source, make_base.stamp(source, page), "python3 website/make_base.py çalıştırılmalı")
                self.assertIn("data-bg=", source)

    SITE = os.path.join(ROOT, "website")

    def _pages(self):
        for folder in ("", "tr"):
            for name in sorted(os.listdir(os.path.join(self.SITE, folder))):
                if name.endswith(".html"):
                    with open(os.path.join(self.SITE, folder, name), encoding="utf-8") as f:
                        yield folder, name, f.read()

    def test_links_and_files_exist(self):
        for folder, name, html in self._pages():
            targets = re.findall(r'(?:href|src|poster|data-tr-href)="([^"]+)"', html)
            targets += [f"/assets/demos/{d}.mp3" for d in re.findall(r'data-(?:fx|dry)="([^"]+)"', html)]
            for target in targets:
                path = target.split("#")[0]
                if not path or re.match(r"[a-z]+:", path):
                    continue
                full = os.path.join(self.SITE, path[1:]) if path.startswith("/") else os.path.join(self.SITE, folder, path)
                full = os.path.normpath(full)
                found = os.path.isfile(full) or os.path.isfile(full + ".html") or os.path.isfile(os.path.join(full, "index.html"))
                self.assertTrue(found, f"{folder}/{name}: {target}")

    def test_every_mic_preset_has_a_demo_in_both_languages(self):
        for page in ("mic-effects.html", "tr/mikrofon-efektleri.html"):
            with open(os.path.join(self.SITE, page), encoding="utf-8") as f:
                demos = set(re.findall(r'data-fx="mic-([^"]+)"', f.read()))
            self.assertEqual(demos, eng.MIC_PRESETS - {"clean"}, page)


class EngineLogTests(unittest.TestCase):
    def test_macos_bundle_knows_its_engine_and_is_signed_last(self):
        def read(*parts):
            with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
                return f.read()
        self.assertIn('"SoundpadEngineDir"', read("SwiftApp", "SoundpadStudio.swift"))
        build, release = read("build.sh"), read(".github", "workflows", "release.yml").split("name: Package")[0]
        self.assertIn("-replace SoundpadEngineDir", build)
        for script in (build, release):  # imzadan sonra pakete dokunan adım imzayı bozar
            self.assertLess(max(script.rindex(x) for x in ("Info.plist\"", "make_icon.py", "swiftc -O")), script.index("codesign --force"))

    def test_launcher_writes_the_log_the_engine_reads(self):
        self.assertEqual(launcher.LOG_PATH, eng.LOG_PATH)
        if os.name != "nt":  # macOS uygulamasının yazdığı yol
            with open(os.path.join(ROOT, "SwiftApp", "SoundpadStudio.swift"), encoding="utf-8") as f:
                self.assertIn(f'"{eng.LOG_PATH}"', f.read())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            script, log = os.path.join(d, "motor.py"), os.path.join(d, "motor.log")
            with open(script, "w", encoding="utf-8") as f:
                f.write("print('Çıkış aygıtı açılamadı: ş ğ İ')")
            procs = []

            def popen(*a, _real=subprocess.Popen, **k):
                procs.append(_real(*a, **k))
                return procs[0]
            with mock.patch.object(launcher, "ENGINE_SCRIPT", script), mock.patch.object(launcher, "LOG_PATH", log), \
                    mock.patch.object(launcher, "engine_alive", side_effect=[False, True]), \
                    mock.patch.object(launcher.subprocess, "Popen", side_effect=popen):
                launcher.start_engine()
            procs[0].wait(20)
            with mock.patch.object(eng, "LOG_PATH", log):
                self.assertIn("ş ğ İ", eng._get_engine_logs())


class EnsureDepsTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.req = os.path.join(d.name, "requirements.txt")
        self._write("numpy\n")
        for p in (mock.patch.object(ensure_deps, "REQUIREMENTS", self.req),
                  mock.patch.object(ensure_deps, "MARKER", os.path.join(d.name, "marker")),
                  mock.patch.object(ensure_deps.sys, "prefix", d.name), mock.patch.dict(os.environ)):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("SOUNDPAD_DEPS_FAILED", None)
        p = mock.patch.object(ensure_deps.subprocess, "run")
        self.pip = p.start()
        self.addCleanup(p.stop)

    def _write(self, text):
        with open(self.req, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def test_pip_runs_only_when_requirements_change(self):
        self.assertTrue(ensure_deps.ensure())
        self.assertTrue(ensure_deps.ensure())
        self._write("numpy\r\n")  # yalnız satır sonu farkı
        self.assertTrue(ensure_deps.ensure())
        self.assertEqual(self.pip.call_count, 1)
        self._write("numpy\npillow\n")
        self.assertTrue(ensure_deps.ensure())
        self.assertEqual(self.pip.call_count, 2)

    def test_offline_start_continues_and_retries_next_time(self):
        self.pip.side_effect = subprocess.CalledProcessError(1, "pip")
        self.assertFalse(ensure_deps.ensure())
        self.assertFalse(ensure_deps.ensure())  # launcher'dan sonra açılan motor beklemesin
        self.assertEqual(self.pip.call_count, 1)
        os.environ.pop("SOUNDPAD_DEPS_FAILED")  # yeni açılış
        self.pip.side_effect = None
        self.assertTrue(ensure_deps.ensure())

    def test_system_python_is_left_alone(self):
        with mock.patch.object(ensure_deps.sys, "base_prefix", sys.prefix):
            self.assertTrue(ensure_deps.ensure())
        self.pip.assert_not_called()

    def test_engine_installs_before_third_party_imports(self):
        with open(os.path.join(ROOT, "engine_server.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertLess(src.index("ensure_deps.ensure()"), src.index("import numpy"))

    def test_update_is_rolled_back_when_packages_fail(self):
        calls = []

        def run(cmd, *a, **k):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, int("ensure_deps.py" in cmd[-1]), "abc123\n", "ağ yok")
        with mock.patch.object(eng.subprocess, "run", side_effect=run), \
                mock.patch.object(eng.os.path, "isdir", return_value=True), \
                mock.patch.object(eng.shutil, "which", return_value="git"), \
                mock.patch.object(eng, "_restart_engine_process") as restart, \
                mock.patch.object(eng.threading, "Thread", side_effect=lambda target, daemon: mock.Mock(start=target)):
            eng.apply_github_update()
        restart.assert_not_called()
        self.assertIn(["git", "reset", "--keep", "abc123"], calls)
        self.assertIn("packages", eng.update_info["message"])


class BrokenConfigTests(unittest.TestCase):
    """config.json'daki bir yazım hatası kullanıcının ayarlarını silmez."""
    BROKEN = '{"spotify_client_secret": "gizli", "mic_gain": 1.5,}'

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "config.json")
        for p in (mock.patch.object(eng, "CONFIG_PATH", self.path), mock.patch.dict(eng.config),
                  mock.patch.object(eng, "config_backup_name", ""), mock.patch.object(eng, "config_save_blocked", False),
                  mock.patch.object(eng.time, "strftime", return_value="20260101-120000")):
            p.start()
            self.addCleanup(p.stop)

    def _load_broken(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(self.BROKEN)
        os.chmod(self.path, 0o644)
        eng.load_config()
        eng.save_config()

    def _read(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_backup_is_kept_private_and_never_overwritten(self):
        first = self.path + ".bak-20260101-120000"
        self._load_broken()
        self.assertEqual(self._read(first), self.BROKEN)
        self.assertEqual(eng.config_backup_name, os.path.basename(first))
        json.loads(self._read(self.path))
        if os.name == "posix":
            self.assertEqual(os.stat(first).st_mode & 0o777, 0o600)
        with open(first, "w", encoding="utf-8") as f:
            f.write("ilk yedek")
        self._load_broken()
        self.assertEqual(self._read(first), "ilk yedek")
        self.assertEqual(self._read(first + "-1"), self.BROKEN)

    def test_file_is_not_overwritten_when_backup_fails(self):
        with mock.patch.object(eng.os, "rename", side_effect=PermissionError(13, "kilitli")):
            self._load_broken()
        self.assertEqual(self._read(self.path), self.BROKEN)
        self.assertTrue(eng.config_backup_name)

    def test_backup_is_gitignored(self):
        self.assertIn("config.json.bak*", self._read(os.path.join(ROOT, ".gitignore")).split())


@unittest.skipUnless(shutil.which("git"), "git bulunamadı")
class UpdaterKeepsLocalWorkTests(unittest.TestCase):
    def test_rollback_keeps_uncommitted_changes(self):
        real_run = subprocess.run
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            up, clone = os.path.join(d, "up"), os.path.join(d, "clone")

            def git(cwd, *args):
                return real_run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", *args],
                                cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

            def write(root, name, text):
                with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                    f.write(text)

            os.mkdir(up)
            git(up, "init", "-q", "-b", "main")
            write(up, "kod.txt", "1")
            write(up, "benim.txt", "orijinal")
            git(up, "add", "-A")
            git(up, "commit", "-qm", "1")
            git(d, "clone", "-q", up, clone)
            old_head = git(clone, "rev-parse", "HEAD")
            write(up, "kod.txt", "2")
            git(up, "commit", "-qam", "2")
            write(clone, "benim.txt", "commit edilmemiş iş")

            def slow_network(cmd, *a, **k):
                res = real_run(cmd, *a, **k)
                if "pull" in cmd:
                    raise subprocess.TimeoutExpired("git pull", 30)
                return res

            with mock.patch.object(eng, "BASE_DIR", clone), \
                    mock.patch.object(eng, "_restart_engine_process") as restart, \
                    mock.patch.object(eng.subprocess, "run", side_effect=slow_network), \
                    mock.patch.object(eng.threading, "Thread", side_effect=lambda target, daemon: mock.Mock(start=target)):
                eng.apply_github_update()
            restart.assert_not_called()
            self.assertEqual(git(clone, "rev-parse", "HEAD"), old_head)
            with open(os.path.join(clone, "benim.txt"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "commit edilmemiş iş")


class DeviceMemoryTests(unittest.TestCase):
    def test_devices_follow_their_name_when_indices_shift(self):
        """AirPods takılınca numaralar kayar; çıkış BlackHole'a, mikrofon başka cihaza düşmemeli."""
        base = [("BlackHole 2ch", 2, 2), ("Mac Mikrofon", 1, 0), ("Mac Hoparlör", 0, 2)]
        airpods = [("AirPods", 1, 0), ("AirPods", 0, 2)]

        def plug(devices):
            devs = [{"name": n, "max_input_channels": i, "max_output_channels": o, "hostapi": 0} for n, i, o in devices]
            eng._devices_cache["data"] = None
            return mock.patch.multiple(eng.sd, query_devices=lambda *a: devs, query_hostapis=lambda *a: [{"name": "Core Audio"}],
                                       default=mock.Mock(device=(1, 2)))

        def start(devices):
            with plug(devices):
                eng.auto_setup_devices(force=False)
            return tuple(eng.config[k] for k in ("out_device", "send_device", "mic_device", "bh_device"))

        cfg = {"out_device": 2, "send_device": 0, "mic_device": 1, "bh_device": 0, "send_enabled": False, "device_names": {}}
        self.addCleanup(eng._devices_cache.update, data=None)
        with mock.patch.dict(eng.config, cfg), mock.patch.object(eng, "save_config"), \
                mock.patch.object(eng, "PLATFORM_NAME", "macos"), mock.patch.object(eng, "_coreaudio_devices", return_value=[]):
            self.assertEqual(start(base), (2, 0, 1, 0))               # eski config: numara korunur, ad öğrenilir
            self.assertEqual(start(airpods + base), (4, 2, 3, 2))     # numaralar iki kaydı
            eng.config["out_device"] = 1                              # kullanıcı AirPods'u seçti
            with plug(airpods + base):
                eng._remember_devices(["out_device"])
            self.assertEqual(start(base), (2, 0, 1, 0))               # AirPods yok: yalnız çıkış hoparlöre düşer
            self.assertFalse(eng.config["send_enabled"])
            self.assertEqual(start(airpods + base), (1, 2, 3, 2))     # AirPods geri geldi: seçim hatırlandı

    def test_same_named_or_renamed_bluetooth_device_is_found_by_id(self):
        def start(*names_and_ids):
            devs = {"inputs": [], "outputs": [{"index": i, "name": n} for i, (n, _) in enumerate(names_and_ids)]}
            with mock.patch.object(eng, "enumerate_devices", return_value=devs), \
                    mock.patch.object(eng, "_coreaudio_devices", return_value=[(n, u, False, True) for n, u in names_and_ids]):
                eng._restore_devices(devs)
            return eng.config["out_device"]

        cfg = {"out_device": 1, "send_device": -1, "mic_device": -1, "bh_device": -1, "device_names": {}, "device_uids": {}}
        with mock.patch.dict(eng.config, cfg):
            self.assertEqual(start(("AirPods", "AA"), ("AirPods", "BB")), 1)
            self.assertEqual(start(("AirPods", "BB"), ("AirPods", "AA")), 0)   # aynı ad, sıra değişti
            self.assertEqual(start(("AirPods", "AA"), ("Yeni Ad", "BB")), 1)   # ad değişti
            self.assertEqual(start(("Yeni Ad", "CC"), ("Hoparlör", "DD")), 0)  # kimlik yok: ada düş


class AutoTuneTests(unittest.TestCase):
    def test_voice_is_locked_to_the_note_without_clicks(self):
        """Vibratolu ses nota üstünde düz kalmalı; mi-fa sınırındaki ses iki nota arasında titrememeli.
        Dizi kromatik: Do majörde olmayan La diyez de kendi notasına oturur."""
        sr = eng.SAMPLE_RATE
        t = np.arange(sr * 2) / sr
        cfg = {k: 0.0 for k in eng.config if k.startswith("mic_") and isinstance(eng.config[k], float)}
        cfg.update(mic_fx_preset="autotune", mic_autotune=0.92)
        for name, midi, notes in (("vibrato", 57.2 + 0.45 * np.sin(2 * np.pi * 5.5 * t), (57,)),
                                  ("sınır", 64.5 + 0.06 * np.sin(2 * np.pi * 4 * t), (64, 65)),
                                  ("kromatik", 58.25 + 0.3 * np.sin(2 * np.pi * 5 * t), (58,))):
            x = 0.3 * np.sin(2 * np.pi * np.cumsum(440 * 2 ** ((midi - 69) / 12)) / sr)
            x = np.repeat(x[:, None], 2, axis=1).astype(np.float32)
            dsp = eng.LiveMicDSP(sr)
            with mock.patch.dict(eng.config, cfg):
                y = np.concatenate([dsp.process(x[i:i + 1024]) for i in range(0, len(x) - 1023, 1024)])[8192:, 0]
            up = np.flatnonzero((y[:-1] < 0) & (y[1:] >= 0))
            zero = up + y[up] / (y[up] - y[up + 1])
            out = 69 + 12 * np.log2(sr / np.diff(zero) / 440)
            with self.subTest(name):
                self.assertLess(min(np.percentile(np.abs(out - n), 95) for n in notes), 0.03)
                self.assertLess(np.abs(np.diff(y, 2)).max(), 0.01)


if __name__ == "__main__":
    unittest.main(verbosity=2)
