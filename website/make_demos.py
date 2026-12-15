"""Sitedeki efekt demolarını motorun kendi DSP koduyla üretir: .venv/bin/python website/make_demos.py

Kaynak sesler assets/demos içindeki talk, sing ve music.mp3. Konuşma ve şarkı Piper'ın kamu malı
LJSpeech sesiyle, müzik koddan sentezlendi. Efekt ayarı değişince yeniden çalıştır.
"""
import os
import subprocess
import sys
from unittest import mock

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import engine_server as eng

OUT = os.path.join(HERE, "assets", "demos")


def load(name):
    raw = subprocess.run([eng.FFMPEG_BIN, "-v", "error", "-i", os.path.join(OUT, f"{name}.mp3"), "-f", "f32le", "-ac", "2", "-ar", "44100", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, "<f4").reshape(-1, 2)


def render(source, dsp, apply_preset, preset, channels, bitrate):
    with mock.patch.dict(eng.config), mock.patch.object(eng, "save_config"):
        apply_preset(preset)
        n = eng.FRAMES
        x = np.concatenate([source, np.zeros((n - len(source) % n, 2), "f4")])
        y = np.concatenate([dsp.process(x[i:i + n]) for i in range(0, len(x), n)])
    subprocess.run([eng.FFMPEG_BIN, "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", "44100", "-i", "-",
                    "-af", "loudnorm=I=-18:TP=-1.5:LRA=11", "-ac", str(channels), "-ar", "44100", "-b:a", bitrate,
                    os.path.join(OUT, f"{apply_preset.__name__.split('_')[1]}-{preset}.mp3")],
                   input=y.astype("<f4").tobytes(), check=True)


talk, sing, music = load("talk"), load("sing"), load("music")
for p in sorted(eng.MIC_PRESETS - {"clean"}):
    render(sing if p == "autotune" else talk, eng.LiveMicDSP(), eng.apply_mic_preset, p, 1, "72k")
for p in ("slowed_reverb", "nightcore", "bass_boost", "underwater", "8d_audio", "lofi_radio", "concert", "vaporwave",
          "club_outside", "phaser_trip", "earrape_bass", "telephone_music", "cathedral"):
    render(music, eng.LiveMusicDSP(), eng.apply_music_preset, p, 2, "112k")
