import base64
import concurrent.futures
import http.client
import json
import os
import shutil
import stat
import struct
import sys
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine_server as eng


def _make_valid_wav(num_frames=64) -> bytes:
    """Create a minimal valid 44.1kHz stereo 16-bit PCM WAV byte payload."""
    data_size = num_frames * 4
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + data_size, b"WAVE",
        b"fmt ", 16, 1, 2, 44100, 44100 * 4, 4, 16,
        b"data", data_size,
    )
    return header + (b"\x00" * data_size)


class SoundpadEngineAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.mkdtemp(prefix="sp_test_")
        cls._orig_sounds = eng.SOUNDS_DIR
        cls._orig_config_path = eng.CONFIG_PATH
        cls._orig_token_path = eng.API_TOKEN_PATH
        cls._orig_token = eng.API_TOKEN
        cls._orig_config = json.loads(json.dumps(eng.config))

        eng.SOUNDS_DIR = os.path.join(cls.tmpdir, "sounds")
        os.makedirs(eng.SOUNDS_DIR, exist_ok=True)
        eng.CONFIG_PATH = os.path.join(cls.tmpdir, "config.json")
        eng.API_TOKEN_PATH = os.path.join(cls.tmpdir, "api_token")
        eng.API_TOKEN = eng.load_or_create_api_token(eng.API_TOKEN_PATH)

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), eng.APIHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        eng.SOUNDS_DIR = cls._orig_sounds
        eng.CONFIG_PATH = cls._orig_config_path
        eng.API_TOKEN_PATH = cls._orig_token_path
        eng.API_TOKEN = cls._orig_token
        eng.config.clear()
        eng.config.update(cls._orig_config)
        shutil.rmtree(cls.tmpdir, ignore_errors=True)

    def _req(self, method, path, body=None, headers=None, auth=True):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        hdrs = {}
        if method == "POST":
            hdrs["Content-Type"] = "application/json"
            if auth:
                hdrs["X-Studio-Token"] = eng.API_TOKEN
        if headers:
            hdrs.update(headers)
        raw = None
        if body is not None:
            raw = body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
        conn.request(method, path, body=raw, headers=hdrs)
        resp = conn.getresponse()
        data = resp.read()
        resp_headers = dict(resp.getheaders())
        conn.close()
        try:
            parsed = json.loads(data.decode("utf-8"))
        except Exception:
            parsed = data.decode("utf-8", errors="ignore")
        return resp.status, parsed, resp_headers

    # --- Phase 2: Security ---

    def test_01_auth_required_for_post(self):
        code, data, _ = self._req("POST", "/settings", {"mic_gain": 0.5}, auth=False)
        self.assertEqual(code, 401)
        self.assertIn("Unauthorized", data.get("error", ""))

        code2, _, _ = self._req("POST", "/settings", {"mic_gain": 0.5}, headers={"X-Studio-Token": "wrong"}, auth=False)
        self.assertEqual(code2, 401)

        code3, data3, _ = self._req("POST", "/settings", {"mic_gain": 0.5}, auth=True)
        self.assertEqual(code3, 200)
        self.assertAlmostEqual(data3["mic_gain"], 0.5, places=2)

    def test_02_web_cookie_session_auth(self):
        code, _, hdrs = self._req("GET", "/")
        self.assertEqual(code, 200)
        sc = hdrs.get("Set-Cookie") or hdrs.get("set-cookie") or ""
        self.assertIn("sp_session=", sc)
        self.assertIn("HttpOnly", sc)
        self.assertIn("SameSite=Strict", sc)
        cookie_val = sc.split(";")[0]
        code2, _, _ = self._req("POST", "/settings", {"overlap": True}, headers={"Cookie": cookie_val}, auth=False)
        self.assertEqual(code2, 200)

    def test_03_host_and_origin_validation(self):
        code, _, _ = self._req("POST", "/settings", {"overlap": True}, headers={"Origin": "https://evil.example"})
        self.assertEqual(code, 403)
        code2, _, _ = self._req("GET", "/state", headers={"Host": "evil.example:18492"})
        self.assertEqual(code2, 403)
        code3, _, _ = self._req("POST", "/settings", {"overlap": True}, headers={"Referer": "https://attacker.tld/p"})
        self.assertEqual(code3, 403)

    def test_04_content_type_invalid_json_and_oversized(self):
        code, _, _ = self._req("POST", "/settings", "{}", headers={"Content-Type": "text/plain"})
        self.assertEqual(code, 415)

        code2, _, _ = self._req("POST", "/settings", "{not valid json")
        self.assertEqual(code2, 400)

        code3, _, _ = self._req("POST", "/settings", "[1, 2, 3]")
        self.assertEqual(code3, 400)

        # Oversized Content-Length header
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.putrequest("POST", "/settings")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("X-Studio-Token", eng.API_TOKEN)
        conn.putheader("Content-Length", str(eng.MAX_JSON_BODY + 100))
        conn.endheaders()
        resp = conn.getresponse()
        resp.read()
        conn.close()
        self.assertEqual(resp.status, 413)

    def test_05_setting_validation_and_clamping(self):
        # String for float -> 400
        code, _, _ = self._req("POST", "/settings", {"mic_gain": "loud"})
        self.assertEqual(code, 400)
        # Bool for float -> 400
        code2, _, _ = self._req("POST", "/settings", {"mic_gain": True})
        self.assertEqual(code2, 400)
        # Unknown key -> 400
        code3, _, _ = self._req("POST", "/settings", {"evil_key": 123})
        self.assertEqual(code3, 400)
        # Out-of-range float clamped safely to max 2.0
        code4, data4, _ = self._req("POST", "/settings", {"mic_gain": 999.0})
        self.assertEqual(code4, 200)
        self.assertEqual(data4["mic_gain"], 2.0)

    # --- Phase 4: File & Media Management ---

    def test_06_path_traversal_and_unsafe_filenames(self):
        for bad in ("../etc/passwd", "..\\windows\\win.ini", "sub/clip.wav", "clip.wav\x00.txt", ""):
            code_p, _, _ = self._req("POST", "/play", {"filename": bad})
            self.assertEqual(code_p, 400, f"Expected 400 for /play {bad!r}")
            code_d, _, _ = self._req("POST", "/delete", {"filename": bad})
            self.assertEqual(code_d, 400, f"Expected 400 for /delete {bad!r}")
            code_r, _, _ = self._req("POST", "/rename", {"filename": bad, "label": "x"})
            self.assertEqual(code_r, 400, f"Expected 400 for /rename {bad!r}")

    def test_07_upload_validation_duplicate_rename_and_delete(self):
        # Unsupported extension
        code_ext, _, _ = self._req("POST", "/upload_sound", {
            "filename": "payload.sh",
            "data_b64": base64.b64encode(b"#!/bin/sh\necho pwn").decode(),
        })
        self.assertEqual(code_ext, 400)

        # Spoofed WAV (text content with .wav extension)
        code_spoof, _, _ = self._req("POST", "/upload_sound", {
            "filename": "fake.wav",
            "data_b64": base64.b64encode(b"NOT_A_WAV_FILE_PAYLOAD_123456").decode(),
        })
        self.assertEqual(code_spoof, 400)

        # Valid WAV upload
        wav_b64 = base64.b64encode(_make_valid_wav()).decode()
        code_ok, data_ok, _ = self._req("POST", "/upload_sound", {"filename": "horn.wav", "data_b64": wav_b64})
        self.assertEqual(code_ok, 200)
        self.assertIn("horn.wav", data_ok["sounds"])

        # Duplicate upload must not overwrite — creates horn_1.wav
        code_dup, data_dup, _ = self._req("POST", "/upload_sound", {"filename": "horn.wav", "data_b64": wav_b64})
        self.assertEqual(code_dup, 200)
        self.assertIn("horn_1.wav", data_dup["sounds"])

        # Rename & delete cleanup
        code_rn, data_rn, _ = self._req("POST", "/rename", {"filename": "horn.wav", "label": "Air Horn"})
        self.assertEqual(code_rn, 200)
        self.assertEqual(data_rn["labels"].get("horn.wav"), "Air Horn")

        code_del, data_del, _ = self._req("POST", "/delete", {"filename": "horn.wav"})
        self.assertEqual(code_del, 200)
        self.assertNotIn("horn.wav", data_del["sounds"])
        self.assertNotIn("horn.wav", data_del["labels"])

    def test_08_temp_file_cleanup_on_failed_video_upload(self):
        # Valid WebM EBML header but truncated/corrupt body so ffmpeg fails
        bad_webm = b"\x1a\x45\xdf\xa3" + b"\x00" * 32
        before = set(os.listdir(tempfile.gettempdir()))
        code, _, _ = self._req("POST", "/upload_sound", {
            "filename": "broken.webm",
            "data_b64": base64.b64encode(bad_webm).decode(),
        })
        self.assertEqual(code, 400)
        after = set(os.listdir(tempfile.gettempdir()))
        leaked = [f for f in (after - before) if f.startswith("sp_up_")]
        self.assertEqual(leaked, [])

    # --- Phase 3: Queue, Playback, Deck A/B & Crossfader ---

    def test_09_queue_operations(self):
        self._req("POST", "/queue_clear", {})
        self._req("POST", "/queue_add", {"id": "1", "title": "Track One", "artist": "A", "front": False})
        self._req("POST", "/queue_add", {"id": "2", "title": "Track Two", "artist": "B", "front": True})
        _, st, _ = self._req("GET", "/state")
        self.assertEqual([t["title"] for t in st["queue"]], ["Track Two", "Track One"])

        self._req("POST", "/queue_remove", {"index": 0})
        _, st2, _ = self._req("GET", "/state")
        self.assertEqual([t["title"] for t in st2["queue"]], ["Track One"])

        self._req("POST", "/queue_clear", {})
        _, st3, _ = self._req("GET", "/state")
        self.assertEqual(st3["queue"], [])

    def test_10_deck_ab_cue_routing_and_crossfader(self):
        code, st, _ = self._req("POST", "/settings", {
            "crossfader": 0.5,
            "deck_a_ear": True,
            "deck_a_send": True,
            "deck_b_ear": True,
            "deck_b_send": False,
            "deck_a_cue": 12.5,
            "deck_b_cue": 24.0,
            "deck_b_mode": "vocal",
        })
        self.assertEqual(code, 200)
        self.assertTrue(st["deck_a_send"])
        self.assertFalse(st["deck_b_send"])
        self.assertEqual(st["deck_b_mode"], "vocal")
        self.assertAlmostEqual(st["deck_b_cue"], 24.0, places=1)

        # Invalid deck_b_mode rejected
        code_bad, _, _ = self._req("POST", "/settings", {"deck_b_mode": "invalid"})
        self.assertEqual(code_bad, 400)

        # Invalid seek rejected
        code_seek, _, _ = self._req("POST", "/seek_music", {"seconds": "abc"})
        self.assertEqual(code_seek, 400)

    def test_11_config_persistence_and_permissions(self):
        self._req("POST", "/settings", {"pad_gain": 1.25})
        self.assertTrue(os.path.exists(eng.CONFIG_PATH))
        with open(eng.CONFIG_PATH, encoding="utf-8") as f:
            saved = json.load(f)
        self.assertAlmostEqual(saved["pad_gain"], 1.25, places=2)
        if os.name != "nt":
            mode = stat.S_IMODE(os.stat(eng.CONFIG_PATH).st_mode)
            self.assertEqual(mode, 0o600)
            tok_mode = stat.S_IMODE(os.stat(eng.API_TOKEN_PATH).st_mode)
            self.assertEqual(tok_mode, 0o600)

    # --- Phase 5: Update System ---

    def test_12_version_comparison_and_failed_update_rollback(self):
        self.assertTrue(eng._parse_ver("v1.5.1") > eng._parse_ver("1.5.0"))
        self.assertFalse(eng._parse_ver("1.5.0") > eng._parse_ver("v1.5.0"))
        self.assertTrue(eng._parse_ver("2.0.0") > eng._parse_ver("1.9.9"))

        calls = []
        def fake_run(cmd, *args, **kwargs):
            calls.append(cmd)
            m = mock.MagicMock()
            if "rev-parse" in cmd:
                m.returncode = 0
                m.stdout = "abc1234\n"
                m.stderr = ""
            elif "pull" in cmd:
                m.returncode = 0
                m.stdout = "Updating..."
                m.stderr = ""
            elif "py_compile" in cmd:
                m.returncode = 1
                m.stdout = ""
                m.stderr = "SyntaxError"
            else:
                m.returncode = 0
                m.stdout = ""
                m.stderr = ""
            return m

        with mock.patch.object(eng.subprocess, "run", side_effect=fake_run), \
             mock.patch.object(eng.os.path, "isdir", return_value=True), \
             mock.patch.object(eng.shutil, "which", return_value="/usr/bin/git"):
            eng.apply_github_update()
            for _ in range(30):
                if not eng.update_info["updating"] and "rolled back" in eng.update_info["message"].lower():
                    break
                time.sleep(0.05)

        self.assertIn("rolled back", eng.update_info["message"].lower())
        self.assertTrue(any("reset" in c and "abc1234" in c for c in calls))

    # --- Phase 7: Concurrency Stress Test ---

    def test_13_concurrent_api_stress(self):
        errors = []
        def worker(i):
            try:
                c1, _, _ = self._req("POST", "/settings", {"music_gain": round((i % 10) * 0.1, 2)})
                c2, _, _ = self._req("POST", "/queue_add", {"id": f"s{i}", "title": f"Song {i}", "artist": "X"})
                c3, st, _ = self._req("GET", "/state")
                if not (c1 == 200 and c2 == 200 and c3 == 200 and isinstance(st, dict)):
                    errors.append((i, c1, c2, c3))
            except Exception as e:
                errors.append((i, repr(e)))

        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            list(ex.map(worker, range(24)))

        self._req("POST", "/queue_clear", {})
        self.assertEqual(errors, [])

    def test_14_temp_mic_fx_restores_custom_sliders(self):
        with eng.state_lock:
            eng.config["mic_fx_preset"] = "custom"
            eng.config["mic_reverb"] = 0.42
            eng.config["mic_pitch_semi"] = -3.5
            eng.config["mic_robot"] = 0.33
        ok = eng.apply_temp_mic_preset("robot", duration_sec=0.12)
        self.assertTrue(ok)
        self.assertEqual(eng.config["mic_fx_preset"], "robot")
        self.assertFalse(eng.apply_temp_mic_preset("nonexistent_preset", duration_sec=0.1))
        time.sleep(0.28)
        self.assertEqual(eng.config["mic_fx_preset"], "custom")
        self.assertAlmostEqual(eng.config["mic_reverb"], 0.42, places=2)
        self.assertAlmostEqual(eng.config["mic_pitch_semi"], -3.5, places=2)
        self.assertAlmostEqual(eng.config["mic_robot"], 0.33, places=2)

    def test_15_ytdlp_url_sanitization(self):
        self.assertEqual(eng._sanitize_media_url("--exec whoami"), "")
        self.assertEqual(eng._sanitize_media_url("file:///etc/passwd"), "")
        self.assertEqual(eng._sanitize_media_url("https://example.com/a.mp3"), "https://example.com/a.mp3")
        self.assertEqual(eng._sanitize_media_url("http://example.com/b.wav"), "http://example.com/b.wav")

    def test_16_all_mic_presets_and_aliases_change_sliders(self):
        slider_keys = ("mic_reverb", "mic_pitch_semi", "mic_drive", "mic_robot", "mic_bitcrush", "mic_echo", "mic_chorus", "mic_autotune")
        for name in sorted(eng.MIC_PRESETS):
            eng.apply_mic_preset("clean")
            resolved = eng.resolve_mic_preset_name(name)
            self.assertEqual(resolved, name)
            eng.apply_mic_preset(resolved)
            vals = [abs(float(eng.config.get(k, 0.0))) for k in slider_keys]
            if name == "clean":
                self.assertEqual(sum(vals), 0.0)
            else:
                self.assertGreater(sum(vals), 0.0, f"Preset '{name}' did not change any mic slider!")
        for alias, target in eng.MIC_PRESET_ALIASES.items():
            self.assertEqual(eng.resolve_mic_preset_name(alias), target)
        eng.apply_mic_preset("clean")

    def test_20_mic_autotune_dsp_runs_cleanly(self):
        import numpy as np
        dsp = eng.LiveMicDSP(48000)
        t = np.arange(512, dtype=np.float32) / 48000.0
        # Slightly sharp A4 (~452 Hz) vocal-like sine
        sig = np.sin(2.0 * np.pi * 452.0 * t)[:, None] * np.ones((1, 2), dtype=np.float32) * 0.4
        with eng.state_lock:
            eng.config["mic_fx_preset"] = "autotune"
            eng.config["mic_autotune"] = 1.0
            eng.config["mic_pitch_semi"] = 0.0
            eng.config["mic_reverb"] = 0.0
            eng.config["mic_echo"] = 0.0
            eng.config["mic_chorus"] = 0.0
        for _ in range(4):
            out = dsp.process(sig)
        self.assertEqual(out.shape, (512, 2))
        self.assertTrue(np.all(np.isfinite(out)))
        self.assertGreater(float(np.max(np.abs(out))), 0.05)
        eng.apply_mic_preset("clean")

    def test_17_sheekbot_sse_trigger_dispatch_dedup_and_stale(self):
        import datetime as _dt
        eng._sheekbot_seen_ids.clear()
        with eng.state_lock:
            eng.config["mic_fx_preset"] = "clean"
            eng.config["sheekbot_fx_duration"] = 0.15
        now_iso = _dt.datetime.now(_dt.timezone.utc).isoformat().replace("+00:00", "Z")
        old_iso = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(seconds=25)).isoformat().replace("+00:00", "Z")

        # 1. Valid test fx trigger (alias 'vader' -> 'darth_vader')
        ok = eng._handle_sheekbot_trigger({
            "id": "evt_1", "name": "fx", "args": "vader",
            "user": "tester", "platform": "sheekbot", "test": True, "createdAt": now_iso,
        })
        self.assertTrue(ok)
        self.assertEqual(eng.config["mic_fx_preset"], "darth_vader")

        # 2. Duplicate event ID is ignored
        self.assertFalse(eng._handle_sheekbot_trigger({
            "id": "evt_1", "name": "fx", "args": "robot",
            "user": "tester", "platform": "sheekbot", "test": True, "createdAt": now_iso,
        }))

        # 3. Stale event (>8s old) is ignored
        self.assertFalse(eng._handle_sheekbot_trigger({
            "id": "evt_old", "name": "fx", "args": "robot",
            "user": "tester", "platform": "sheekbot", "test": True, "createdAt": old_iso,
        }))

        # 4. Unsafe path traversal pad arg is rejected
        self.assertFalse(eng._handle_sheekbot_trigger({
            "id": "evt_bad", "name": "pad", "args": "../../etc/passwd",
            "user": "tester", "platform": "sheekbot", "createdAt": now_iso,
        }))

        time.sleep(0.28)
        self.assertEqual(eng.config["mic_fx_preset"], "clean")

    def test_18_sheekbot_fx_duration_no_reconnect_and_replaced_preserves_enabled(self):
        # 1. Updating only fx_duration must NOT call restart_sheekbot_sse
        eng.config["sheekbot_token"] = "sbk_test_token_1234567890"
        eng.config["sheekbot_enabled"] = True
        with mock.patch.object(eng, "restart_sheekbot_sse") as mock_restart:
            code, _, _ = self._req("POST", "/sheekbot_config", {"fx_duration": 22.0})
            self.assertEqual(code, 200)
            self.assertEqual(eng.config["sheekbot_fx_duration"], 22.0)
            mock_restart.assert_not_called()

        # 2. Stale worker receiving 'replaced' after gen bump must not disable config
        class FakeResp:
            def __init__(self, lines):
                self._lines = list(lines)
                self.closed = False
            def readline(self):
                return self._lines.pop(0) if self._lines else b""
            def close(self):
                self.closed = True
            def __enter__(self):
                return self
            def __exit__(self, *a):
                self.close()

        fake_resp = FakeResp([b"event: replaced\n", b"data: {}\n", b"\n"])
        with mock.patch.object(eng.urllib.request, "urlopen", return_value=fake_resp):
            eng._sheekbot_sse_gen = 100
            eng.sheekbot_status = "SSE Canlı Bağlı"
            old_stop = threading.Event()
            # Run with stale generation 99 (simulating a worker superseded by restart)
            eng._sheekbot_sse_worker(99, old_stop)
            self.assertTrue(eng.config["sheekbot_enabled"])
            self.assertEqual(eng.sheekbot_status, "SSE Canlı Bağlı")

            # Run as current generation 100 receiving replaced: stops session, keeps sheekbot_enabled=True
            cur_stop = threading.Event()
            eng._sheekbot_sse_worker(100, cur_stop)
            self.assertTrue(eng.config["sheekbot_enabled"])
            self.assertIn("replaced", eng.sheekbot_status)

    def test_19_sheekbot_allowlist_normalization_and_user_priority(self):
        with mock.patch.object(eng, "list_sound_files", return_value=["sheekbot_air_horn.mp3", "sheekbot_coin.mp3"]):
            eng.config.setdefault("labels", {})["sheekbot_air_horn.mp3"] = "Air Horn!"
            self.assertEqual(eng._match_local_sound_allowlist("airhorn"), "sheekbot_air_horn.mp3")
            self.assertEqual(eng._match_local_sound_allowlist("air-horn"), "sheekbot_air_horn.mp3")
            self.assertEqual(eng._match_local_sound_allowlist("Air Horn"), "sheekbot_air_horn.mp3")
            self.assertEqual(eng._match_local_sound_allowlist("coin"), "sheekbot_coin.mp3")

        # User's own clip must win over imported sheekbot_* clip
        with mock.patch.object(eng, "list_sound_files", return_value=["sheekbot_air_horn.mp3", "airhorn.mp3"]):
            self.assertEqual(eng._match_local_sound_allowlist("airhorn"), "airhorn.mp3")
            self.assertEqual(eng._match_local_sound_allowlist("Air Horn"), "airhorn.mp3")

        # Path traversal still rejected
        self.assertIsNone(eng._match_local_sound_allowlist("../../etc/passwd"))

    def test_21_pad_image_upload_accepts_only_images(self):
        open(os.path.join(eng.SOUNDS_DIR, "pad.mp3"), "wb").close()
        png = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 16).decode()
        with mock.patch.object(eng, "PAD_IMAGES_DIR", os.path.join(self.tmpdir, "pad_images")):
            for name, data in (("a.png", base64.b64encode(b"<script>").decode()), ("a.html", png), ("a.png", "%%")):
                status = self._req("POST", "/set_pad_image", {"name": "pad.mp3", "filename": name, "data_b64": data})[0]
                self.assertEqual(status, 400, name)
            self.assertFalse(os.path.exists(eng.PAD_IMAGES_DIR))
            status = self._req("POST", "/set_pad_image", {"name": "pad.mp3", "filename": "../../x.PNG", "data_b64": png})[0]
            self.assertEqual(status, 200)
            self.assertEqual(os.listdir(eng.PAD_IMAGES_DIR), ["pad.mp3.png"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
