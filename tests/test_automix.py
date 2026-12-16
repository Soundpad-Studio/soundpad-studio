"""Auto-Mix: gerçek mikser ve Auto-Mix thread'i, sahte ses kartı ve sanal saatle."""
import os
import sys
import threading
import time
import unittest
import urllib.request
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine_server as eng

BLOCK = eng.FRAMES / eng.SAMPLE_RATE


class _Clock:
    """Saat yalnız ses kartı blok yazdıkça ilerler; 60 sn'lik parça saniyeler içinde çalar."""
    strftime = staticmethod(time.strftime)

    def __init__(self):
        self.now = 1000.0
        self.stopped = threading.Event()

    def time(self):
        return self.now

    monotonic = time

    def sleep(self, sec):
        end = self.now + sec
        while self.now < end and not self.stopped.is_set():
            time.sleep(0.0005)


class AutoMixTests(unittest.TestCase):
    def setUp(self):
        self.clock = clock = _Clock()
        self.heard = heard = []   # (saat, parça no, blok no)
        self.level = None         # sabit ses seviyesi (kayıt testi)
        self.tracks = {}          # başlık -> (açılma sn, süre sn); süre 0 = açılmıyor

        class Out:
            def write(self, _):
                clock.now += BLOCK
                time.sleep(0.0002)

        class Reader(eng._DeckReader):
            def next_block(self, session, ended):
                blk = super().next_block(session, ended)
                if blk is not None:
                    v = int(round(float(blk[-1, 1]) or float(blk[0, 1])))
                    heard.append((clock.now, v // 10000, v % 10000))
                return blk

        def pump(targets, start, duration, is_active, is_paused, q, lock, set_proc, on_resolved, on_playing, label):
            name = next(n for n in self.tracks if n in targets[0])
            open_sec, length = self.tracks[name]
            clock.sleep(open_sec)
            for i in range(int(length / BLOCK)):
                blk = np.full((eng.FRAMES, 2), self.level or int(name[1:]) * 10000 + i, dtype="float32")
                while is_active():
                    if not is_paused():
                        with lock:
                            if not is_active():
                                break
                            try:
                                q.put_nowait(blk)
                                break
                            except eng.queue.Full:
                                pass
                    time.sleep(0.001)
                if not is_active():
                    return True, False
                if i == 0:
                    on_playing()
            return length > 0, length > 0 and is_active()

        self.play_next = mock.Mock()
        for name, new in (
            ("time", clock), ("stop_event", clock.stopped), ("_DeckReader", Reader), ("_pump_deck_audio", pump),
            ("play_next_in_list", self.play_next), ("save_config", mock.Mock()), ("auto_setup_devices", mock.Mock()),
            ("log_engine", mock.Mock()), ("_open_stream_with_sr", lambda inp, idx, ch, label: (None if inp else Out(), eng.SAMPLE_RATE)),
        ):
            p = mock.patch.object(eng, name, new)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(eng.config, {"mic_gain": 0.0, "bh_gain": 0.0, "send_enabled": False, "shuffle_mode": False,
                                         "music_gain": 0.5, "deck_b_gain": 0.8, "crossfader": 0.0, "autoplay_next": True,
                                         "music_fx_preset": "clean", "music_pitch_semi": 0.0, "music_reverb": 0.0,
                                         "music_bass": 0.0, "music_lowpass": 0.0, "music_8d": 0.0})
        p.start()
        self.addCleanup(p.stop)
        self.mixer = threading.Thread(target=eng.mixer_worker, daemon=True)
        self.addCleanup(self._shutdown)

    def _shutdown(self):
        eng.stop_event.set()
        eng.stop_playlist_automix()
        eng.stop_music_stream(clear_track_id=True)
        eng.stop_deck_b_stream(clear_info=True)
        self.mixer.join(5)

    def _start(self, *tracks, duration=None):
        self.tracks = {f"T{i}": t for i, t in enumerate(tracks)}
        items = [{"id": n, "title": n, "duration": t[1] if duration is None else duration} for n, t in self.tracks.items()]
        p = mock.patch.object(eng, "track_list", items)
        p.start()
        self.addCleanup(p.stop)
        self.assertTrue(eng.start_playlist_automix())
        self.mixer.start()

    def _until(self, cond, virtual_sec):
        end = self.clock.now + virtual_sec
        while not cond() and self.clock.now < end:
            time.sleep(0.005)
        return cond()

    def _first(self, track):
        return next((h for h in list(self.heard) if h[1] == track), None)

    def _longest_silence(self):
        t = [h[0] for h in list(self.heard)]
        return max(np.diff(t))

    def test_slow_track_starts_from_its_intro_without_silence(self):
        self._start((0, 70), (30, 70))
        self.assertTrue(self._until(lambda: eng.automix_lead == "B", 120))
        self.assertEqual(self._first(1)[2], 0)
        self.assertLess(self._longest_silence(), 0.2)

    def test_next_track_is_not_heard_before_the_transition(self):
        self._start((0, 70), (1, 70))
        self.assertTrue(self._until(lambda: self._first(1), 120))
        at, _, block = self._first(1)
        last_lead = [h for h in list(self.heard) if h[1] == 0 and h[0] <= at][-1]
        self.assertEqual(block, 0)
        self.assertGreater(last_lead[2] * BLOCK, 58)

    def test_broken_track_is_skipped_without_silence(self):
        self._start((0, 70), (2, 0), (2, 0), (2, 70))
        self.assertTrue(self._until(lambda: eng.automix_lead == "B", 120))
        self.assertEqual(eng.automix_index, 3)
        self.assertEqual(self._first(3)[2], 0)
        self.assertLess(self._longest_silence(), 0.2)

    def test_stops_with_a_message_when_nothing_opens(self):
        self._start((0, 0), (1, 0), (1, 0))
        self.assertTrue(self._until(lambda: not eng.automix_active, 60))
        self.assertIn("hiçbir şarkı açılamadı", eng.automix_status)

    def test_playing_song_survives_when_the_rest_cannot_open(self):
        self._start((0, 70), (1, 0))
        with mock.patch.object(eng, "_play_track_on_deck", side_effect=lambda deck, tr, hold=False: (
                self.tracks.update(T0=(0, 0)), real(deck, tr, hold=hold))):
            self.assertTrue(self._until(lambda: not eng.automix_active, 60))
            self.assertTrue(self._until(lambda: self.heard[-1][2] * BLOCK > 69, 60))
        self.assertIn("hiçbir şarkı açılamadı", eng.automix_status)

    def test_track_without_duration_still_moves_on_and_list_does_not_interfere(self):
        self._start((0, 60), (40, 60), duration=0)
        self.assertTrue(self._until(lambda: eng.automix_lead == "B", 160))
        self.assertEqual(self._first(1)[2], 0)
        self.play_next.assert_not_called()

    def _post(self, path):
        srv = eng.ThreadingHTTPServer(("127.0.0.1", 0), eng.APIHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            urllib.request.urlopen(urllib.request.Request(
                f"http://127.0.0.1:{srv.server_port}{path}", b"{}",
                {"X-Studio-Token": eng.API_TOKEN, "Content-Type": "application/json"}), timeout=5).read()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_stop_buttons_also_stop_automix(self):
        self._start((0, 70), (0, 70))
        for path in ("/stop_all", "/stop_music", "/deck_b_stop"):
            with self.subTest(path):
                self.assertTrue(self._until(lambda: eng.deck_b_pcm_queue.qsize() > 100, 60))
                self._post(path)
                self.assertFalse(eng.automix_active)
                self.assertEqual(eng.deck_state["B"], "stopped")
                self.clock.sleep(60)
                self.assertIsNone(self._first(1))
                self.assertTrue(eng.start_playlist_automix())

    def test_smart_mix_takes_over_from_automix(self):
        self._start((0, 70), (0, 200), (0, 70))
        self.assertTrue(self._until(lambda: eng.deck_b_pcm_queue.qsize() > 100, 60))
        self.assertTrue(eng.start_smart_mix())
        self.assertFalse(eng.automix_active)
        self.assertTrue(self._until(lambda: "Tamamlandı" in eng.automix_status, 60))
        self.clock.sleep(90)
        self.assertEqual((eng.deck_b_title, eng.config["crossfader"]), ("T1", 1.0))
        self.assertIsNone(self._first(2))  # Auto-Mix araya girip parça değiştirmedi
        blocks = [h[2] for h in list(self.heard) if h[1] == 1]
        self.assertEqual(blocks, list(range(blocks[0], blocks[0] + len(blocks))))

    def test_automix_cancels_a_running_smart_mix(self):
        gen = eng._smart_mix_gen
        self._start((0, 70), (0, 70))
        self.assertGreater(eng._smart_mix_gen, gen)

    def test_quick_off_on_leaves_one_worker(self):
        self._start((0, 70), (0, 70))
        for _ in range(5):
            eng.stop_playlist_automix()
            eng.start_playlist_automix()
        self.clock.sleep(5)
        self.assertEqual(len([t for t in threading.enumerate() if "_automix_worker" in t.name]), 1)
        self.assertTrue(eng.automix_active)

    def test_recording_level_does_not_follow_the_volume_slider(self):
        self.level = 0.2
        self._start((0, 60), (0, 60))
        levels = []
        for gain in (0.3, 1.0):
            eng.config["music_gain"] = gain
            self.clock.sleep(2)
            while not eng.recording_queue.empty():
                eng.recording_queue.get_nowait()
            with mock.patch.object(eng, "recording_active", True):
                self.clock.sleep(1)
            levels.append(float(np.abs(eng.recording_queue.get_nowait()).mean()))
        self.assertGreater(levels[0], 0.01)
        self.assertAlmostEqual(levels[0] / levels[1], 1.0, delta=0.1)


real = eng._play_track_on_deck

if __name__ == "__main__":
    unittest.main()
