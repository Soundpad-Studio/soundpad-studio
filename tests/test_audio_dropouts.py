"""Ses kesintisi regresyon testleri (donanım gerektirmez)."""
import os
import queue
import sys
import threading
import time
import unittest
import urllib.request
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine_server as eng


def _blk(v=0.5):
    return np.full((eng.FRAMES, 2), v, dtype="float32")


class DeckReaderTests(unittest.TestCase):
    def test_underrun_fades_then_rebuffers(self):
        q = queue.Queue()
        r = eng._DeckReader(q, "deck_a")
        before = eng.audio_health["deck_a"]
        for _ in range(eng.DECK_START_BLOCKS):
            q.put(_blk())
        out = [r.next_block(1, False) for _ in range(eng.DECK_START_BLOCKS)]
        self.assertAlmostEqual(float(out[0][0, 0]), 0.0)
        self.assertAlmostEqual(float(out[-1][-1, 0]), 0.0)
        self.assertEqual(eng.audio_health["deck_a"], before + 1)
        q.put(_blk())
        self.assertIsNone(r.next_block(1, False))
        for _ in range(eng.DECK_REBUFFER_BLOCKS):
            q.put(_blk())
        self.assertIsNotNone(r.next_block(1, False))

    def test_end_of_track_is_not_a_dropout(self):
        q = queue.Queue()
        r = eng._DeckReader(q, "deck_b")
        before = eng.audio_health["deck_b"]
        q.put(_blk())
        self.assertIsNotNone(r.next_block(1, True))
        self.assertIsNone(r.next_block(1, True))
        self.assertEqual(eng.audio_health["deck_b"], before)


class ClockBridgeTests(unittest.TestCase):
    def test_resampling_is_continuous_across_blocks(self):
        t = np.arange(eng.FRAMES * 60) / 44100.0
        x = np.repeat(np.sin(2 * np.pi * 440 * t).astype("float32")[:, None], 2, axis=1)
        b = eng._ClockBridge(44100, 48000)
        y = np.concatenate([b.convert(x[i:i + eng.FRAMES]) for i in range(0, len(x), eng.FRAMES)])[200:, 0]
        self.assertLess(float(np.max(np.abs(np.diff(y, 2)))), 1.2 * (2 * np.pi * 440 / 48000) ** 2)

    def test_absorbs_clock_drift(self):
        b = eng._ClockBridge(44100, 44100, eng.FRAMES * 2.25, "mic")
        before = eng.audio_health["mic"]
        pushed = 0.0
        for i in range(6000):  # ~140 sn, +1000 ppm
            pushed += eng.FRAMES * 1.001
            while pushed >= eng.FRAMES:
                b.push(_blk())
                pushed -= eng.FRAMES
            self.assertEqual(len(b.pull(eng.FRAMES)), eng.FRAMES)
        self.assertEqual(eng.audio_health["mic"], before)

    def test_grows_for_a_device_that_delivers_in_bursts(self):
        # BlackHole 2ch'te ölçüldü: 23 ms'lik bloklar yerine ~90 ms'de bir dört blok birden geliyor
        b = eng._ClockBridge(44100, 44100, eng.FRAMES * 2.25, "bh")
        before = eng.audio_health["bh"]
        for i in range(4000):  # ~90 sn
            if i % 4 == 0:
                for _ in range(4):
                    b.push(_blk())
            b.pull(eng.FRAMES)
            if i == 400:
                settled = eng.audio_health["bh"]
        self.assertLessEqual(settled - before, 4)
        self.assertEqual(eng.audio_health["bh"], settled)  # büyüdükten sonra hiç kesilmiyor
        self.assertLessEqual(b.target, eng._ClockBridge.GROW_LIMIT)


class NoiseGateTests(unittest.TestCase):
    def test_short_dip_does_not_cut_speech(self):
        g = eng._NoiseGate()
        g.process(_blk(0.1), 0.03)
        for _ in range(4):
            self.assertGreater(float(np.abs(g.process(_blk(0.01), 0.03)).min()), 0.0)
        for _ in range(30):
            out = g.process(_blk(0.01), 0.03)
        self.assertEqual(float(np.abs(out).max()), 0.0)


class PauseTailTests(unittest.TestCase):
    def test_pause_works_after_ffmpeg_finished(self):
        srv = eng.ThreadingHTTPServer(("127.0.0.1", 0), eng.APIHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            for path, q, flag in (
                ("/toggle_pause", eng.music_pcm_queue, "music_paused"),
                ("/deck_b_toggle_pause", eng.deck_b_pcm_queue, "deck_b_paused"),
            ):
                q.put(_blk())
                req = urllib.request.Request(
                    f"http://127.0.0.1:{srv.server_port}{path}", b'{"paused": true}',
                    {"X-Studio-Token": eng.API_TOKEN, "Content-Type": "application/json"},
                )
                urllib.request.urlopen(req, timeout=5).read()
                self.assertTrue(getattr(eng, flag), path)
                q.get_nowait()
                setattr(eng, flag, False)
        finally:
            srv.shutdown()
            srv.server_close()


class StaleBlockTests(unittest.TestCase):
    def test_stopped_stream_leaves_nothing_in_the_buffer(self):
        class Ffmpeg:
            """Hiç bitmeyen ses akışı."""
            def __init__(self, *a, **k):
                self.stdout = mock.Mock(read=lambda n: b"\0" * n)
                self.stderr = mock.Mock(readline=lambda: b"")

            def terminate(self):
                pass

            def wait(self, timeout=None):
                return 0
        url = eng.subprocess.CompletedProcess([], 0, "http://x/ses", "")
        decks = (("A", eng.start_music_stream, eng.stop_music_stream, "music_pcm_queue"),
                 ("B", eng.start_deck_b_stream, eng.stop_deck_b_stream, "deck_b_pcm_queue"))
        for name, start, stop, queue_name in decks:
            q = eng.queue.Queue(maxsize=4)
            with self.subTest(name), mock.patch.object(eng, queue_name, q), \
                    mock.patch.object(eng.subprocess, "run", return_value=url), mock.patch.object(eng.subprocess, "Popen", Ffmpeg):
                for _ in range(15):
                    start("test")
                    end = time.monotonic() + 5
                    while not q.full() and time.monotonic() < end:
                        time.sleep(0.005)
                    self.assertTrue(q.full())
                    time.sleep(0.02)  # üretici dolu kuyrukta beklesin
                    stop()
                    time.sleep(0.02)
                    self.assertEqual(q.qsize(), 0)


class PitchShiftTests(unittest.TestCase):
    def test_read_position_rounding_does_not_crash_the_mixer(self):
        for cls in (eng.LiveMicDSP, eng.LiveMusicDSP, eng.LiveDeckBDSP):
            dsp = cls()
            dsp.ps_write, dsp.ps_phase = 0, 1.5e-9  # okuma konumu -0.0000076: float32'de 8192'ye yuvarlanır
            out = dsp._pitch_shift_realtime(np.ones((eng.FRAMES, 2), dtype="float32"), 1e-9)
            self.assertLessEqual(float(np.abs(out).max()), 1.01)


if __name__ == "__main__":
    unittest.main()
