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
  const own = {style: {}, dataset: {}, value: '', textContent: '', innerHTML: '', checked: false, handlers: {},
    classList: {add() {}, remove() {}, toggle() {}, contains: () => false},
    addEventListener(t, f) { own.handlers[t] = f; }};
  return new Proxy(own, {get: (t, k) => k in t ? t[k] : () => mk()});
}
const byId = id => els[id] || (els[id] = mk());
const win = {addEventListener() {}, innerWidth: 1000, innerHeight: 800, location: {origin: 'http://x', search: ''}, open() {}};
const ctx = {window: win, console, URLSearchParams, setTimeout: () => 0, setInterval: () => 0, clearTimeout() {}, btoa,
  navigator: {}, localStorage: {getItem: () => null, setItem() {}}, location: win.location, requestAnimationFrame() {},
  document: {getElementById: byId, querySelectorAll: () => [], querySelector: () => null, addEventListener() {}, createElement: mk,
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
  out[name] = ['musicListGrid', 'soundsGrid', 'selOut', 'selMic'].map(i => byId(i).innerHTML).join('\n');
  if (name === 'rename') { byId('renameInput').value = 'yeni'; fire('soundsGrid', 'keydown', undefined, {id: 'renameInput'}); }
  else { fire('musicListGrid', 'click'); fire('soundsGrid', 'click', 'play'); }
}
console.log(JSON.stringify({out, calls}));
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
            "tracks": {**base, "view_mode": "tracks", "search_results": [track], "active_list_title": "t"},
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
        for name, html in self._run(EVIL)["out"].items():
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
                found = set(re.findall(r"(?<![\d.@])1\.\d+\.\d+(?![\d.])", f.read()))
            self.assertEqual(found, {eng.APP_VERSION}, rel)
        with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
            self.assertIn(f"## v{eng.APP_VERSION} ", f.read())


class RecordingSafetyTests(unittest.TestCase):
    """İçinde ses olan kayıt hiçbir hatada silinmez."""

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
