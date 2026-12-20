import base64
from collections import deque
import ctypes
import glob
import hmac
import json
import math
import os
import queue
import random
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import datetime
import urllib.error
import urllib.request
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional
from urllib.parse import urlparse

for _stream in (sys.stdout, sys.stderr):  # Türkçe karakter, kod sayfası farklı Windows'ta print'i çökertmesin
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

if __name__ == "__main__":
    import ensure_deps
    ensure_deps.ensure()  # üçüncü taraf import'lardan önce olmalı

import numpy as np
import sounddevice as sd

try:
    import soundfile as sf
except ImportError:
    sf = None

try:
    import spotipy
    from spotipy.oauth2 import SpotifyOAuth
except ImportError:
    spotipy = None
    SpotifyOAuth = None

try:
    from pedalboard import (
        Pedalboard,
        Reverb as PBReverb,
        Distortion as PBDistortion,
        HighpassFilter,
        LowpassFilter,
        Chorus as PBChorus,
        Delay as PBDelay,
        LowShelfFilter,
        HighShelfFilter,
        Phaser as PBPhaser,
        Compressor as PBCompressor,
    )
    HAS_PEDALBOARD = True
except Exception:
    HAS_PEDALBOARD = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUNDS_DIR = os.path.join(BASE_DIR, "sounds")
PAD_IMAGES_DIR = os.path.join(BASE_DIR, "pad_images")
WEB_UI_PATH = os.path.join(BASE_DIR, "web", "index.html")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
# macOS uygulaması, launcher ve motor aynı dosyayı kullanır (macOS'ta gettempdir() /tmp değildir)
# SOUNDPAD_PORT yalnızca test için: çalışan stüdyoya dokunmadan ikinci bir motor açar
PORT = int(os.environ.get("SOUNDPAD_PORT") or 18492)
LOG_PATH = os.path.join(tempfile.gettempdir() if os.name == "nt" else "/tmp", "byk1lla_engine.log" if PORT == 18492 else f"byk1lla_engine-{PORT}.log")
SPOTIFY_CACHE_PATH = os.path.expanduser("~/.byk1lla_spotify_cache")
API_TOKEN_PATH = os.path.expanduser("~/.byk1lla_api_token")

SPOTIFY_CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID", "")
SPOTIFY_CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET", "")
SPOTIFY_REDIRECT_URI = os.environ.get("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")
SPOTIFY_SCOPE = "user-read-currently-playing user-read-playback-state user-modify-playback-state user-library-read playlist-read-private playlist-read-collaborative"

APP_VERSION = "1.7.2"
GITHUB_REPO = "Soundpad-Studio/soundpad-studio"
SAMPLE_RATE = 44100
FRAMES = 1024

MAX_JSON_BODY = 1 * 1024 * 1024        # 1 MiB for standard API calls
MAX_UPLOAD_BODY = 32 * 1024 * 1024     # 32 MiB for /upload_sound and /set_pad_image
MAX_UPLOAD_DECODED = 24 * 1024 * 1024  # 24 MiB decoded media ceiling
ALLOWED_AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".flac", ".m4a"}
ALLOWED_VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm"}
ALLOWED_MEDIA_EXTS = ALLOWED_AUDIO_EXTS | ALLOWED_VIDEO_EXTS
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}", "127.0.0.1", "localhost"}
ALLOWED_ORIGINS = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}

state_lock = threading.RLock()


def load_or_create_api_token(token_path=None) -> str:
    path = token_path or API_TOKEN_PATH
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                tok = f.read().strip()
            if len(tok) >= 24:
                try:
                    os.chmod(path, 0o600)
                except OSError:
                    pass
                return tok
    except OSError:
        pass
    tok = secrets.token_urlsafe(32)
    try:
        parent = os.path.dirname(path) or "."
        os.makedirs(parent, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".sp_tok_", dir=parent)
        try:
            os.chmod(tmp, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(tok)
            os.replace(tmp, path)
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    except OSError:
        pass
    return tok


API_TOKEN = load_or_create_api_token()


def get_platform_name():
    if sys.platform == "darwin":
        return "macos"
    if os.name == "nt" or sys.platform.startswith("win"):
        return "windows"
    return "linux"


PLATFORM_NAME = get_platform_name()


def resolve_bin(name, fallback):
    names = [f"{name}.exe", name] if os.name == "nt" else [name]
    venv_dir = "Scripts" if os.name == "nt" else "bin"
    for n in names:
        for candidate in (
            os.path.join(os.path.dirname(sys.executable), n),
            os.path.join(BASE_DIR, ".venv", venv_dir, n),
        ):
            if os.path.exists(candidate):
                return candidate
        found = shutil.which(n)
        if found:
            return found
    if os.name != "nt":
        hb_candidate = os.path.join("/opt/homebrew/bin", name)
        if os.path.exists(hb_candidate):
            return hb_candidate
    return fallback


YT_DLP_BIN = resolve_bin("yt-dlp", "yt-dlp")
FFMPEG_BIN = resolve_bin("ffmpeg", "ffmpeg")

config = {
    "mic_device": -1,
    "bh_device": -1,
    "out_device": -1,
    "send_device": -1,
    "send_enabled": True,
    "mic_gain": 0.85,
    "bh_gain": 0.0,
    "pad_gain": 1.0,
    "pad_pitch": 1.0,
    "music_gain": 0.75,
    "dc_music_gain": 0.75,
    "live_follow": False,
    "autoplay_next": True,
    "shuffle_mode": False,
    "overlap": True,
    "loops": {},
    "hotkeys": {},
    "labels": {},
    "pad_images": {},
    "stop_hotkey": "",
    "mic_fx_preset": "clean",
    "mic_reverb": 0.0,
    "mic_pitch_semi": 0.0,
    "mic_drive": 0.0,
    "mic_robot": 0.0,
    "mic_bitcrush": 0.0,
    "mic_echo": 0.0,
    "mic_chorus": 0.0,
    "mic_autotune": 0.0,
    "mic_monitor": False,
    "music_fx_preset": "clean",
    "music_pitch_semi": 0.0,
    "music_reverb": 0.0,
    "music_bass": 0.0,
    "music_lowpass": 0.0,
    "music_8d": 0.0,
    "deck_b_gain": 0.85,
    "deck_b_pitch_semi": 0.0,
    "deck_b_mode": "full",
    "crossfader": 0.5,
    "deck_a_ear": True,
    "deck_a_send": True,
    "deck_b_ear": True,
    "deck_b_send": False,
    "deck_a_cue": 0.0,
    "deck_b_cue": 0.0,
    "noise_gate": 0.0,
    "limiter_enabled": True,
}

config_backup_name = ""        # bozuk config.json'un yedeği; arayüzde uyarı olarak gösterilir
config_save_blocked = False    # yedek alınamadıysa kullanıcının dosyasının üstüne yazılmaz


def load_config():
    """config.json'u yükler; okunamıyorsa ezmek yerine 0600 izinli, zaman damgalı bir ada taşır."""
    global config_backup_name, config_save_blocked
    if not os.path.exists(CONFIG_PATH):
        return
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8-sig") as f:
            config.update(json.load(f))
        return
    except Exception as e:
        print(f"[config] config.json okunamadı: {e}", flush=True)
    base = f"{CONFIG_PATH}.bak-{time.strftime('%Y%m%d-%H%M%S')}"
    backup, n = base, 1
    while os.path.exists(backup):
        backup, n = f"{base}-{n}", n + 1
    try:
        os.chmod(CONFIG_PATH, 0o600)  # içinde Spotify secret olabilir
        os.rename(CONFIG_PATH, backup)
        config_backup_name = os.path.basename(backup)
        print(f"[config] varsayılan ayarlar yüklendi, eski dosya: {backup}", flush=True)
    except OSError as e:
        config_save_blocked = True
        config_backup_name = os.path.basename(CONFIG_PATH)
        print(f"[config] yedek alınamadı, ayarlar bu oturumda kaydedilmeyecek: {e}", flush=True)


load_config()


_config_save_lock = threading.Lock()  # aynı anda iki kayıt: Windows'ta erişim hatası, her yerde eski ayarın yeniyi ezmesi


def save_config():
    """Atomic, thread-safe config persistence with restricted 0600 permissions."""
    if config_save_blocked:
        return
    with _config_save_lock:
        with state_lock:
            snapshot = json.loads(json.dumps(config))
        try:
            parent = os.path.dirname(CONFIG_PATH) or "."
            os.makedirs(parent, exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=".config_", suffix=".tmp", dir=parent)
            try:
                try:
                    os.chmod(tmp, 0o600)
                except OSError:
                    pass
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(snapshot, f, indent=2, ensure_ascii=False)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, CONFIG_PATH)
                try:
                    os.chmod(CONFIG_PATH, 0o600)
                except OSError:
                    pass
            except Exception:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
        except Exception as e:
            print(f"[config] kaydetme hatası: {e}", flush=True)


SETTING_FLOAT_RANGES = {
    "mic_gain": (0.0, 2.0),
    "bh_gain": (0.0, 2.0),
    "pad_gain": (0.0, 2.0),
    "pad_pitch": (0.5, 2.0),
    "music_gain": (0.0, 2.0),
    "dc_music_gain": (0.0, 2.0),
    "mic_reverb": (0.0, 1.0),
    "mic_pitch_semi": (-12.0, 12.0),
    "mic_drive": (0.0, 1.0),
    "mic_robot": (0.0, 1.0),
    "mic_bitcrush": (0.0, 1.0),
    "mic_echo": (0.0, 1.0),
    "mic_chorus": (0.0, 1.0),
    "mic_autotune": (0.0, 1.0),
    "music_pitch_semi": (-12.0, 12.0),
    "music_reverb": (0.0, 1.0),
    "music_bass": (0.0, 1.0),
    "music_lowpass": (0.0, 1.0),
    "music_8d": (0.0, 1.0),
    "deck_b_gain": (0.0, 2.0),
    "deck_b_pitch_semi": (-12.0, 12.0),
    "crossfader": (0.0, 1.0),
    "deck_a_cue": (0.0, 86400.0),
    "deck_b_cue": (0.0, 86400.0),
    "noise_gate": (0.0, 0.5),
}
SETTING_BOOL_KEYS = {
    "live_follow", "autoplay_next", "shuffle_mode", "overlap",
    "mic_monitor", "limiter_enabled", "deck_a_ear", "deck_a_send",
    "deck_b_ear", "deck_b_send",
}
VALID_DECK_B_MODES = {"full", "vocal", "beat"}


def validate_setting(key: str, raw_val):
    if key in SETTING_FLOAT_RANGES:
        if isinstance(raw_val, bool) or not isinstance(raw_val, (int, float)):
            return False, None, f"Invalid numeric value for '{key}'"
        v = float(raw_val)
        if not math.isfinite(v):
            return False, None, f"Non-finite value for '{key}'"
        lo, hi = SETTING_FLOAT_RANGES[key]
        return True, max(lo, min(hi, v)), None
    if key in SETTING_BOOL_KEYS:
        if not isinstance(raw_val, bool):
            return False, None, f"Invalid boolean value for '{key}'"
        return True, raw_val, None
    if key == "deck_b_mode":
        s = str(raw_val or "").strip().lower()
        if s not in VALID_DECK_B_MODES:
            return False, None, f"Invalid deck_b_mode '{s}'"
        return True, s, None
    if key == "stop_hotkey":
        if not isinstance(raw_val, str):
            return False, None, "Invalid stop_hotkey"
        hk = raw_val.strip().lower()[:1]
        return True, hk, None
    return False, None, f"Unknown setting '{key}'"


def _sanitize_filename(name: str):
    """Reject traversal/control chars and produce a safe single-segment filename."""
    if not isinstance(name, str):
        return None
    if "\x00" in name or "/" in name or "\\" in name or ".." in name:
        return None
    cleaned = re.sub(r"[\x00-\x1f\x7f<>:\"|?*]", "", name).strip().strip(".")
    if not cleaned or len(cleaned) > 180:
        return None
    return cleaned


def _resolve_sound_path(fn: str):
    """Return canonical path strictly inside SOUNDS_DIR, or None if invalid/traversal."""
    safe = _sanitize_filename(fn)
    if not safe:
        return None, None
    root = os.path.realpath(SOUNDS_DIR)
    candidate = os.path.realpath(os.path.join(root, safe))
    if os.path.commonpath([root, candidate]) != root or candidate == root:
        return None, None
    return safe, candidate


def _unique_sound_path(filename: str):
    """Return a non-colliding path inside SOUNDS_DIR so uploads never overwrite existing clips."""
    safe, target = _resolve_sound_path(filename)
    if not safe or not target:
        return None, None
    if not os.path.exists(target):
        return safe, target
    stem, ext = os.path.splitext(safe)
    for i in range(1, 1000):
        cand_name = f"{stem}_{i}{ext}"
        s2, t2 = _resolve_sound_path(cand_name)
        if s2 and t2 and not os.path.exists(t2):
            return s2, t2
    return None, None


def _is_image_bytes(raw: bytes, ext: str) -> bool:
    if ext == ".webp":
        return raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
    magic = {".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff", ".gif": b"GIF8"}.get(ext)
    return bool(magic) and raw.startswith(magic)


def _verify_media_bytes(raw: bytes, ext: str) -> bool:
    """Verify magic bytes match a supported audio/video container format."""
    if not raw or len(raw) < 12:
        return False
    ext = (ext or "").lower()
    if ext not in ALLOWED_MEDIA_EXTS:
        return False
    head = raw[:16]
    if ext == ".wav":
        return head[:4] == b"RIFF" and head[8:12] == b"WAVE"
    if ext == ".ogg":
        return head[:4] == b"OggS"
    if ext == ".flac":
        return head[:4] == b"fLaC"
    if ext == ".mp3":
        if head[:3] == b"ID3":
            return True
        # MPEG audio frame sync (11 set bits: 0xFF 0xE0..0xFF)
        if head[0] == 0xFF and (head[1] & 0xE0) == 0xE0:
            return True
        return False
    if ext in (".m4a", ".mp4", ".mov"):
        return b"ftyp" in raw[:32]
    if ext in (".webm", ".mkv"):
        return head[:4] == b"\x1a\x45\xdf\xa3"
    return False


def _atomic_write_bytes(dest_path: str, data: bytes):
    parent = os.path.dirname(dest_path) or "."
    os.makedirs(parent, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".sp_media_", dir=parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, dest_path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class LiveMicDSP:
    def __init__(self, sr=SAMPLE_RATE):
        self.sr = sr
        delays = [1323, 1987, 2741, 3697, 5113]
        self.comb_bufs = [np.zeros((d, 2), dtype=np.float32) for d in delays]
        self.comb_pos = [0 for _ in delays]
        self.ring_phase = 0.0
        self.bp_low_state = np.zeros(2, dtype=np.float32)
        self.bp_high_state = np.zeros(2, dtype=np.float32)
        # Gerçek zamanlı düşük gecikmeli çift okuyuculu pitch shift tamponu
        self.ps_len = 4096
        self.ps_buf = np.zeros((self.ps_len, 2), dtype=np.float32)
        self.ps_write = 0
        self.ps_phase = 0.0
        self._pb_sig = None
        self._pb_board = None
        # Gerçek zamanlı Auto-Tune
        self.at_len = 1536      # perde penceresi; ortası ölçülen an
        self.at_pmax = int(sr / 75.0) + 4   # en uzun periyot (75 Hz)
        self.at_lat = self.at_len // 2 + self.at_pmax + 2  # tane tamamlanmadan çıkış verilmez
        self.at_t = 4096        # girişin mutlak sonu
        self.at_in = np.zeros((self.at_t, 2), dtype=np.float32)
        self.at_out = self.at_t - self.at_lat   # sıradaki çıkış örneğinin mutlak yeri
        self.at_acc = np.zeros((0, 2))
        self.at_w = np.zeros(0)
        self.at_s = self.at_a = float(self.at_t - self.at_len // 2)  # sentez / analiz işaretleri
        self.at_marks = [(self.at_s, None, 0.0)]  # (ölçülen an, periyot, düzeltme)
        self.at_raw = 0.0       # miktarla ölçeklenmemiş düzeltme
        self.at_note = None     # tutulan nota
        self.at_voiced = False

    def _autotune_pitch(self, win: np.ndarray):
        """Pencerenin ortasındaki perde: (midi, periyot). Ses yoksa ya da perdesizse None."""
        ds = win.reshape(-1, 2).mean(axis=1)  # 2x küçültme
        ds = ds - ds.mean()
        if float(np.sqrt(np.mean(ds * ds))) < 0.008:
            return None
        n = len(ds)
        sr_ds = self.sr / 2.0
        lo, hi = int(sr_ds / 1000.0), min(n // 2, int(sr_ds / 75.0))
        ac = np.fft.irfft(np.abs(np.fft.rfft(ds, 2 * n)) ** 2)[:hi + 2]
        # Örtüşen kısmın enerjisine böl: yoksa kısa periyotlar kayrılıp perde tiz ölçülüyor
        e = np.concatenate(([0.0], np.cumsum(ds * ds)))
        lags = np.arange(hi + 2)
        r = 2.0 * ac / (e[n - lags] + e[n] - e[lags] + 1e-9)
        peaks = np.flatnonzero((r[lo:hi] > r[lo - 1:hi - 1]) & (r[lo:hi] >= r[lo + 1:hi + 1])) + lo
        if not len(peaks) or r[peaks].max() < 0.6:
            return None
        i = int(peaks[np.argmax(r[peaks] > 0.88 * r[peaks].max())])  # ilk güçlü tepe: oktav altına düşme
        y0, y1, y2 = r[i - 1:i + 2]
        period = 2.0 * (i + 0.5 * (y2 - y0) / (2.0 * y1 - y0 - y2 + 1e-12))
        return 69.0 + 12.0 * math.log2(self.sr / period / 440.0), period

    def _autotune(self, x: np.ndarray, amt: float) -> np.ndarray:
        """Sesi en yakın yarım sese oturtur (kromatik: şarkı hangi tonda olursa olsun yanlış notaya çekmez).

        TD-PSOLA: giriş, ses tellerinin darbelerine hizalı iki periyotluk Hann tanelerine bölünür,
        taneler hedef notanın periyoduyla üst üste konur. Sesi hızlandırıp periyot atlamadığı için
        atlama cızırtısı yok; taneler dalgaya hizalı olduğundan vibratoda da perde düz kalır.
        """
        n, H, half = len(x), self.at_len, self.at_len // 2
        self.at_in = np.concatenate((self.at_in, x))[-(4096 + n):]
        T = self.at_t = self.at_t + n
        base = T - len(self.at_in)
        mono = self.at_in.mean(axis=1)

        # Miktar = oturma hızı: 0.9 ve üstü anında (robotik), düşükken vibrato korunur
        speed = min(1.0, (amt / 0.9) ** 4)
        hops = max(1, n // 256)
        for k in range(1, hops + 1):
            end = T - n + n * k // hops
            found = self._autotune_pitch(mono[end - H - base:end - base])
            if found is None:
                self.at_note = None
                self.at_raw = 0.0
                self.at_marks.append((end - half, None, 0.0))
                continue
            midi, period = found
            note = round(midi)
            # İki nota arasında titremesin: yenisi belirgin yakın değilse eskide kal (oktav farkı önemsiz)
            if self.at_note is not None:
                held = self.at_note + 12 * round((note - self.at_note) / 12.0)
                if abs(held - midi) < abs(note - midi) + 0.6:
                    note = held
            self.at_note = note
            self.at_raw += (note - midi - self.at_raw) * speed
            self.at_marks.append((end - half, min(period, self.at_pmax - 2), self.at_raw * min(1.0, 2.0 * amt)))
        del self.at_marks[:-64]

        need = int(T - half + self.at_pmax + 2 - self.at_out)
        if len(self.at_w) < need:
            self.at_acc = np.concatenate((self.at_acc, np.zeros((need - len(self.at_w), 2))))
            self.at_w = np.concatenate((self.at_w, np.zeros(need - len(self.at_w))))
        # Tane, ortası ölçülmüş an olana kadar beklenir: düzeltme o anın sesine denk gelir
        while self.at_s <= T - half:
            s = self.at_s
            _, P, semi = min(self.at_marks, key=lambda m: abs(m[0] - s))
            ratio = 2.0 ** (semi / 12.0)
            voiced = P is not None
            if not voiced:
                P, ratio = 256.0, 1.0   # perdesiz: sabit tanelerle olduğu gibi geçir
            if voiced and not self.at_voiced:
                # Ses başlarken tane, periyodun en güçlü darbesine ortalanır: yoksa darbe pencere kenarına düşer, tiz cızırdar
                c, L = int(round(self.at_a)) - base, int(P) // 2
                self.at_a += int(np.argmax(np.abs(mono[c - L:c + L]))) - L
            self.at_voiced = voiced
            while self.at_a + P <= s:
                self.at_a += P
                if voiced:
                    # Vibratoda periyot pencere ortalamasından sapar: tane bir öncekine en çok benzeyen yere kayar
                    c, L, r = int(round(self.at_a)) - base, int(P) // 2, max(2, int(0.08 * P))
                    old_c = int(round(self.at_a - P)) - base
                    ref = mono[old_c - L:old_c + L]
                    seg = mono[c - r - L:c + r + L]
                    e = np.concatenate(([0.0], np.cumsum(seg * seg)))
                    cc = np.correlate(seg, ref, "valid") / np.sqrt(e[2 * L:] - e[:-2 * L] + 1e-9)
                    k = int(np.argmax(cc))
                    frac = 0.0
                    if 0 < k < 2 * r:
                        y0, y1, y2 = cc[k - 1:k + 2]
                        frac = 0.5 * (y0 - y2) / (y0 - 2.0 * y1 + y2 - 1e-12)
                    self.at_a += c - old_c - P + k - r + frac
            t = np.arange(math.ceil(s - P), math.floor(s + P) + 1)
            win = 0.5 - 0.5 * np.cos(np.pi * (t - s + P) / P)
            src = t + (self.at_a - s) - base
            i0 = np.floor(src).astype(np.int64)
            f = (src - i0)[:, None]
            j = t - self.at_out
            self.at_acc[j] += (self.at_in[i0] * (1.0 - f) + self.at_in[i0 + 1] * f) * win[:, None]
            self.at_w[j] += win
            self.at_s += P / ratio

        # Pencere toplamına bölmek perde yükselirken artan örtüşmenin sesi şişirmesini önler
        out = self.at_acc[:n] / np.maximum(self.at_w[:n], 0.05)[:, None]
        self.at_acc, self.at_w = self.at_acc[n:], self.at_w[n:]
        self.at_out += n
        return out.astype(np.float32)

    def _pitch_shift_realtime(self, x: np.ndarray, semitones: float) -> np.ndarray:
        n = x.shape[0]
        L = self.ps_len
        w_idx = (self.ps_write + np.arange(n, dtype=np.int32)) % L
        self.ps_buf[w_idx] = x
        self.ps_write = (self.ps_write + n) % L

        ratio = 2.0 ** (semitones / 12.0)
        # Okuma hızı farkı: ratio > 1 ise tampona yaklaşır, < 1 ise uzaklaşır
        step = (1.0 - ratio) / float(L // 2)
        phases = (self.ps_phase + np.arange(n, dtype=np.float32) * step) % 1.0
        self.ps_phase = float((self.ps_phase + n * step) % 1.0)

        p1 = phases
        p2 = (phases + 0.5) % 1.0
        # Pürüzsüz Hann kosinüs penceresi (köşesiz sıfır cızırtı!)
        g1 = 0.5 * (1.0 - np.cos(2.0 * np.pi * p1))
        g2 = 0.5 * (1.0 - np.cos(2.0 * np.pi * p2))

        half_L = float(L // 2)
        # İkinci % L: float32'de (-küçük) % L tam L'ye yuvarlanıp tamponu taşırıyordu
        r1 = (w_idx.astype(np.float32) - (p1 * half_L + 64.0)) % L % L
        r2 = (w_idx.astype(np.float32) - (p2 * half_L + 64.0)) % L % L

        i1_0 = np.floor(r1).astype(np.int32)
        f1 = (r1 - i1_0)[:, None]
        s1 = self.ps_buf[i1_0] * (1.0 - f1) + self.ps_buf[(i1_0 + 1) % L] * f1

        i2_0 = np.floor(r2).astype(np.int32)
        f2 = (r2 - i2_0)[:, None]
        s2 = self.ps_buf[i2_0] * (1.0 - f2) + self.ps_buf[(i2_0 + 1) % L] * f2

        return (s1 * g1[:, None] + s2 * g2[:, None]).astype(np.float32)

    def _get_pb_board(self, reverb_amt, drive_amt, radio_mode, echo_amt=0.0, chorus_amt=0.0, phaser_mode=False, podcast_mode=False):
        if not HAS_PEDALBOARD:
            return None
        # Sadece boolean topoloji değiştiğinde board'u yeniden kur; knob dönerken parametreleri yerinde (in-place) güncelle!
        topo = (radio_mode, phaser_mode, podcast_mode)
        if topo != self._pb_sig or self._pb_board is None:
            chain = []
            if podcast_mode:
                chain.append(HighpassFilter(cutoff_frequency_hz=85.0))
                chain.append(LowShelfFilter(cutoff_frequency_hz=140.0, gain_db=3.5, q=0.7))
                chain.append(HighShelfFilter(cutoff_frequency_hz=6500.0, gain_db=3.0, q=0.7))
                chain.append(PBCompressor(threshold_db=-18.0, ratio=3.5, attack_ms=8.0, release_ms=120.0))
            if radio_mode:
                chain.append(HighpassFilter(cutoff_frequency_hz=380.0))
                chain.append(LowpassFilter(cutoff_frequency_hz=3100.0))
            if phaser_mode:
                chain.append(PBPhaser(rate_hz=0.8, depth=0.65, feedback=0.45, mix=0.55))
            self._pb_chorus = PBChorus(rate_hz=1.4, depth=0.25, mix=0.0)
            self._pb_drive = PBDistortion(drive_db=0.0)
            self._pb_delay = PBDelay(delay_seconds=0.24, feedback=0.25, mix=0.0)
            self._pb_reverb = PBReverb(room_size=0.4, damping=0.45, wet_level=0.0, dry_level=0.92)
            chain.extend([self._pb_chorus, self._pb_drive, self._pb_delay, self._pb_reverb])
            self._pb_board = Pedalboard(chain)
            self._pb_sig = topo

        # Yerinde (in-place) pürüzsüz parametre güncelleme — sıfır cızırtı!
        self._pb_chorus.rate_hz = float(1.4 + chorus_amt * 1.8)
        self._pb_chorus.depth = float(min(0.85, 0.25 + chorus_amt * 0.60))
        self._pb_chorus.mix = float(min(0.70, chorus_amt * 0.70)) if chorus_amt > 0.01 else 0.0
        self._pb_drive.drive_db = float(drive_amt * 20.0) if drive_amt > 0.01 else 0.0
        self._pb_delay.feedback = float(min(0.70, 0.22 + echo_amt * 0.42))
        self._pb_delay.mix = float(min(0.60, echo_amt * 0.55)) if echo_amt > 0.01 else 0.0
        self._pb_reverb.room_size = float(min(0.95, 0.35 + reverb_amt * 0.58))
        self._pb_reverb.wet_level = float(min(0.78, reverb_amt * 0.68)) if reverb_amt > 0.01 else 0.0
        self._pb_reverb.dry_level = float(max(0.72, 1.0 - reverb_amt * 0.22))
        return self._pb_board

    def process(self, block: np.ndarray) -> np.ndarray:
        preset = str(config.get("mic_fx_preset", "clean"))
        reverb_amt = float(config.get("mic_reverb", 0.0))
        pitch_semi = float(config.get("mic_pitch_semi", 0.0))
        drive_amt = float(config.get("mic_drive", 0.0))
        robot_amt = float(config.get("mic_robot", 0.0))
        crush_amt = float(config.get("mic_bitcrush", 0.0))
        echo_amt = float(config.get("mic_echo", 0.0))
        chorus_amt = float(config.get("mic_chorus", 0.0))
        autotune_amt = float(config.get("mic_autotune", 0.0))
        radio_mode = preset in ("radio", "megaphone", "telephone", "darth_vader")
        phaser_mode = preset in ("ghost", "cyberpunk")
        podcast_mode = (preset == "podcast")

        if (
            preset == "clean"
            and reverb_amt <= 0.01
            and abs(pitch_semi) < 0.2
            and drive_amt <= 0.01
            and robot_amt <= 0.01
            and crush_amt <= 0.01
            and echo_amt <= 0.01
            and chorus_amt <= 0.01
            and autotune_amt <= 0.01
        ):
            return np.clip(block, -1.0, 1.0).astype(np.float32)

        x = block.astype(np.float32, copy=True)
        n = x.shape[0]

        if autotune_amt > 0.01:
            x = self._autotune(x, autotune_amt)
        if abs(pitch_semi) >= 0.05:
            x = self._pitch_shift_realtime(x, pitch_semi)

        board = self._get_pb_board(reverb_amt, drive_amt, radio_mode, echo_amt, chorus_amt, phaser_mode, podcast_mode)
        if board is not None:
            try:
                x = board(x, self.sr, reset=False)
            except Exception:
                pass
        else:
            if radio_mode:
                alpha_hp = 0.94
                out_bp = np.empty_like(x)
                lp_s = self.bp_low_state.copy()
                hp_s = self.bp_high_state.copy()
                for i in range(n):
                    hp_s = alpha_hp * (hp_s + x[i] - lp_s)
                    lp_s = x[i]
                    out_bp[i] = hp_s
                self.bp_low_state = lp_s
                self.bp_high_state = hp_s
                x = np.tanh(out_bp * (2.5 + drive_amt * 6.0)) * 0.75
            elif drive_amt > 0.01:
                gain_d = 1.0 + drive_amt * 9.0
                x = np.tanh(x * gain_d) / math.tanh(min(5.0, gain_d))

            if reverb_amt > 0.01:
                wet = np.zeros_like(x)
                fb = min(0.84, 0.35 + reverb_amt * 0.48)
                for b_idx, buf in enumerate(self.comb_bufs):
                    d_len = buf.shape[0]
                    p = self.comb_pos[b_idx]
                    for i in range(n):
                        delayed = buf[p]
                        buf[p] = x[i] + delayed * fb
                        wet[i] += delayed
                        p = (p + 1) % d_len
                    self.comb_pos[b_idx] = p
                x = x + (wet / len(self.comb_bufs)) * (reverb_amt * 1.15)

        if robot_amt > 0.01:
            t = (np.arange(n, dtype=np.float32) + self.ring_phase) / float(self.sr)
            self.ring_phase = (self.ring_phase + n) % self.sr
            carrier = np.sin(2.0 * np.pi * 52.0 * t)[:, None]
            x = x * (1.0 - robot_amt * 0.7) + (x * carrier) * (robot_amt * 1.2)

        if crush_amt > 0.01:
            step_hold = max(1, int(1 + crush_amt * 14))
            levels_q = max(4.0, 64.0 * (1.0 - crush_amt * 0.88))
            crushed = x[::step_hold]
            crushed = np.repeat(crushed, step_hold, axis=0)[:n]
            x = np.round(crushed * levels_q) / levels_q

        # Yumuşak soft-knee limiter — hard clip cızırtısını tamamen önler!
        return (np.tanh(x * 0.90) / 0.7163).astype(np.float32)


mic_dsp = LiveMicDSP(SAMPLE_RATE)


class LiveMusicDSP:
    def __init__(self, sr=SAMPLE_RATE):
        self.sr = sr
        self.ps_len = 8192
        self.ps_buf = np.zeros((self.ps_len, 2), dtype=np.float32)
        self.ps_write = 0
        self.ps_phase = 0.0
        self.pan_phase = 0.0
        self._pb_sig = None
        self._pb_board = None

    def _pitch_shift_realtime(self, x: np.ndarray, semitones: float) -> np.ndarray:
        n = x.shape[0]
        L = self.ps_len
        w_idx = (self.ps_write + np.arange(n, dtype=np.int32)) % L
        self.ps_buf[w_idx] = x
        self.ps_write = (self.ps_write + n) % L

        ratio = 2.0 ** (semitones / 12.0)
        step = (1.0 - ratio) / float(L // 2)
        phases = (self.ps_phase + np.arange(n, dtype=np.float32) * step) % 1.0
        self.ps_phase = float((self.ps_phase + n * step) % 1.0)

        p1 = phases
        p2 = (phases + 0.5) % 1.0
        g1 = 0.5 * (1.0 - np.cos(2.0 * np.pi * p1))
        g2 = 0.5 * (1.0 - np.cos(2.0 * np.pi * p2))

        half_L = float(L // 2)
        # İkinci % L: float32'de (-küçük) % L tam L'ye yuvarlanıp tamponu taşırıyordu
        r1 = (w_idx.astype(np.float32) - (p1 * half_L + 64.0)) % L % L
        r2 = (w_idx.astype(np.float32) - (p2 * half_L + 64.0)) % L % L

        i1_0 = np.floor(r1).astype(np.int32)
        f1 = (r1 - i1_0)[:, None]
        s1 = self.ps_buf[i1_0] * (1.0 - f1) + self.ps_buf[(i1_0 + 1) % L] * f1

        i2_0 = np.floor(r2).astype(np.int32)
        f2 = (r2 - i2_0)[:, None]
        s2 = self.ps_buf[i2_0] * (1.0 - f2) + self.ps_buf[(i2_0 + 1) % L] * f2

        return (s1 * g1[:, None] + s2 * g2[:, None]).astype(np.float32)

    def _get_pb_board(self, reverb_amt, bass_amt, lowpass_amt, lofi_mode, phaser_mode=False, drive_mode=False, phone_mode=False):
        if not HAS_PEDALBOARD:
            return None
        topo = (lofi_mode, phaser_mode, drive_mode, phone_mode)
        if topo != self._pb_sig or self._pb_board is None:
            chain = []
            if lofi_mode or phone_mode:
                chain.append(HighpassFilter(cutoff_frequency_hz=360.0 if phone_mode else 320.0))
            if phone_mode:
                chain.append(LowpassFilter(cutoff_frequency_hz=3000.0))
                chain.append(PBDistortion(drive_db=5.0))
            if drive_mode:
                chain.append(PBDistortion(drive_db=10.5))
            if phaser_mode:
                chain.append(PBPhaser(rate_hz=0.45, depth=0.72, feedback=0.5, mix=0.55))
            self._pb_bass = LowShelfFilter(cutoff_frequency_hz=125.0, gain_db=0.0, q=0.75)
            self._pb_lp = LowpassFilter(cutoff_frequency_hz=19500.0)
            self._pb_reverb = PBReverb(room_size=0.4, damping=0.40, wet_level=0.0, dry_level=0.92)
            chain.extend([self._pb_bass, self._pb_lp, self._pb_reverb])
            self._pb_board = Pedalboard(chain)
            self._pb_sig = topo

        self._pb_bass.gain_db = float(min(12.0, bass_amt * (12.0 if drive_mode else 10.5))) if bass_amt > 0.01 else 0.0
        cutoff = 19500.0 * ((380.0 / 19500.0) ** lowpass_amt) if lowpass_amt > 0.01 else 19500.0
        self._pb_lp.cutoff_frequency_hz = float(cutoff)
        self._pb_reverb.room_size = float(min(0.95, 0.35 + reverb_amt * 0.58))
        self._pb_reverb.wet_level = float(min(0.75, reverb_amt * 0.62)) if reverb_amt > 0.01 else 0.0
        self._pb_reverb.dry_level = float(max(0.72, 1.0 - reverb_amt * 0.22))
        return self._pb_board

    def process(self, block: np.ndarray, cfg=None) -> np.ndarray:
        """cfg: dışa aktarmanın sabitlediği ayarlar. Verilmezse canlı ayarlar."""
        live = cfg is None
        cfg = config if live else cfg
        preset = str(cfg.get("music_fx_preset", "clean"))
        pitch_semi = float(cfg.get("music_pitch_semi", 0.0))
        reverb_amt = float(cfg.get("music_reverb", 0.0))
        bass_amt = float(cfg.get("music_bass", 0.0))
        lowpass_amt = float(cfg.get("music_lowpass", 0.0))
        pan8d_amt = float(cfg.get("music_8d", 0.0))
        lofi_mode = (preset == "lofi_radio")
        phaser_mode = preset in ("vaporwave", "phaser_trip")
        drive_mode = (preset == "earrape_bass")
        phone_mode = (preset == "telephone_music")

        if (
            preset == "clean"
            and abs(pitch_semi) < 0.15
            and reverb_amt <= 0.01
            and bass_amt <= 0.01
            and lowpass_amt <= 0.01
            and pan8d_amt <= 0.01
        ):
            return block

        x = block.astype(np.float32, copy=True)
        n = x.shape[0]

        if abs(pitch_semi) >= 0.15:
            x = self._pitch_shift_realtime(x, pitch_semi)

        board = self._get_pb_board(reverb_amt, bass_amt, lowpass_amt, lofi_mode, phaser_mode, drive_mode, phone_mode)
        if board is not None:
            try:
                x = board(x, self.sr, reset=False)
            except Exception:
                if not live:
                    raise  # efektsiz dosyayı efektli diye kaydetme

        if pan8d_amt > 0.01:
            t = (np.arange(n, dtype=np.float32) + self.pan_phase) / float(self.sr)
            self.pan_phase = (self.pan_phase + n) % (self.sr * 100)
            lfo = np.sin(2.0 * np.pi * 0.18 * t)  # -1..+1 yavaş 8D dönüş
            left_gain = 1.0 - pan8d_amt * 0.45 * (1.0 + lfo)
            right_gain = 1.0 - pan8d_amt * 0.45 * (1.0 - lfo)
            x[:, 0] *= left_gain
            x[:, 1] *= right_gain

        # Soft-knee headroom koruması — bass + reverb üst üste gelince cızırtı/clipping yapmaz!
        return (np.tanh(x * 0.88) / 0.7064).astype(np.float32)


music_dsp = LiveMusicDSP(SAMPLE_RATE)


class LiveDeckBDSP:
    def __init__(self, sr=SAMPLE_RATE):
        self.sr = sr
        self.ps_len = 8192
        self.ps_buf = np.zeros((self.ps_len, 2), dtype=np.float32)
        self.ps_write = 0
        self.ps_phase = 0.0
        self._pb_sig = None
        self._pb_board = None

    def _pitch_shift_realtime(self, x: np.ndarray, semitones: float) -> np.ndarray:
        n = x.shape[0]
        L = self.ps_len
        w_idx = (self.ps_write + np.arange(n, dtype=np.int32)) % L
        self.ps_buf[w_idx] = x
        self.ps_write = (self.ps_write + n) % L
        ratio = 2.0 ** (semitones / 12.0)
        step = (1.0 - ratio) / float(L // 2)
        phases = (self.ps_phase + np.arange(n, dtype=np.float32) * step) % 1.0
        self.ps_phase = float((self.ps_phase + n * step) % 1.0)
        p1 = phases
        p2 = (phases + 0.5) % 1.0
        g1 = 0.5 * (1.0 - np.cos(2.0 * np.pi * p1))
        g2 = 0.5 * (1.0 - np.cos(2.0 * np.pi * p2))
        half_L = float(L // 2)
        # İkinci % L: float32'de (-küçük) % L tam L'ye yuvarlanıp tamponu taşırıyordu
        r1 = (w_idx.astype(np.float32) - (p1 * half_L + 64.0)) % L % L
        r2 = (w_idx.astype(np.float32) - (p2 * half_L + 64.0)) % L % L
        i1_0 = np.floor(r1).astype(np.int32)
        f1 = (r1 - i1_0)[:, None]
        s1 = self.ps_buf[i1_0] * (1.0 - f1) + self.ps_buf[(i1_0 + 1) % L] * f1
        i2_0 = np.floor(r2).astype(np.int32)
        f2 = (r2 - i2_0)[:, None]
        s2 = self.ps_buf[i2_0] * (1.0 - f2) + self.ps_buf[(i2_0 + 1) % L] * f2
        return (s1 * g1[:, None] + s2 * g2[:, None]).astype(np.float32)

    def _get_pb_board(self, mode: str):
        if not HAS_PEDALBOARD or mode == "full":
            return None
        if mode == self._pb_sig and self._pb_board is not None:
            return self._pb_board
        chain = []
        if mode == "vocal":
            # Vokal öne çıkar: sub-bass kes, orta-vokal bandını parlat
            chain.append(HighpassFilter(cutoff_frequency_hz=260.0))
            chain.append(LowpassFilter(cutoff_frequency_hz=7200.0))
            chain.append(HighShelfFilter(cutoff_frequency_hz=2400.0, gain_db=3.5, q=0.7))
        elif mode == "beat":
            # Beat / Bass altyapı: tiz vokali yumuşat, bası güçlendir
            chain.append(LowpassFilter(cutoff_frequency_hz=520.0))
            chain.append(LowShelfFilter(cutoff_frequency_hz=120.0, gain_db=7.0, q=0.8))
        self._pb_board = Pedalboard(chain) if chain else None
        self._pb_sig = mode
        return self._pb_board

    def process(self, block: np.ndarray) -> np.ndarray:
        pitch_semi = float(config.get("deck_b_pitch_semi", 0.0))
        mode = str(config.get("deck_b_mode", "full")).lower()
        if abs(pitch_semi) < 0.15 and mode == "full":
            return block
        x = block.astype(np.float32, copy=True)
        if abs(pitch_semi) >= 0.15:
            x = self._pitch_shift_realtime(x, pitch_semi)
        board = self._get_pb_board(mode)
        if board is not None:
            try:
                x = board(x, self.sr, reset=False)
            except Exception:
                pass
        # Soft-knee headroom koruması — bass + reverb üst üste gelince cızırtı/clipping yapmaz!
        return (np.tanh(x * 0.88) / 0.7064).astype(np.float32)


deck_b_dsp = LiveDeckBDSP(SAMPLE_RATE)

active_sounds = []
audio_cache = {}
audio_lock = threading.Lock()
stream_reset_event = threading.Event()
stop_event = threading.Event()
_sound_seq = 0
last_mixer_status = "Hazır"
levels = {"ear": 0.0, "send": 0.0, "music": 0.0}

# ~30 sn çözülmüş ses (deste başına ~10 MB): kısa internet kesintileri duyulmasın
DECK_BUFFER_BLOCKS = int(30.0 * SAMPLE_RATE / FRAMES)
DECK_START_BLOCKS = int(1.0 * SAMPLE_RATE / FRAMES)  # ~1 sn; 0.23 sn iken YouTube'un yavaş ilk saniyesinde takılıyordu
DECK_REBUFFER_BLOCKS = int(2.0 * SAMPLE_RATE / FRAMES)  # kesinti sonrası ~2 sn biriktir
# Kesinti teşhisi: deck_* = internet/akış, out/send/mic/bh = ses cihazı veya CPU
audio_health = {"deck_a": 0, "deck_b": 0, "out": 0, "send": 0, "mic": 0, "bh": 0}
# stopped | loading | done (akış bitti, tamponda ses olabilir) | failed (hiç ses gelmedi)
deck_state = {"A": "stopped", "B": "stopped"}
deck_hold = {"A": False, "B": False}  # True: tampon dolar ama mikser çalmaz (Auto-Mix ön yüklemesi)
music_pcm_queue = queue.Queue(maxsize=DECK_BUFFER_BLOCKS)
music_stop_event = threading.Event()
music_proc_lock = threading.Lock()
music_session_id = 0
current_music_proc = None

# Deck B (DJ Mashup second deck)
deck_b_pcm_queue = queue.Queue(maxsize=DECK_BUFFER_BLOCKS)
deck_b_stop_event = threading.Event()
deck_b_proc_lock = threading.Lock()
deck_b_session_id = 0
deck_b_proc = None
deck_b_query = ""
deck_b_title = ""
deck_b_artist = ""
deck_b_art = ""
deck_b_duration = 0.0
deck_b_pos = 0.0
deck_b_paused = False
deck_b_status = "Hazır"
current_music_track_id = ""
current_music_query = ""
current_music_title = ""
current_music_artist = ""
current_music_art = ""
current_music_duration = 0.0
current_music_pos = 0.0
music_paused = False
music_status_text = "Hazır"
track_list = []
play_queue = []
playlists = []
active_list_title = "Arama / Liste"
view_mode = "tracks"
active_playlist_info = {}
_spotify_client = None


def apply_mic_preset(preset_name: str):
    p = (preset_name or "clean").lower()
    config["mic_fx_preset"] = p
    base = {"mic_reverb": 0.0, "mic_pitch_semi": 0.0, "mic_drive": 0.0, "mic_robot": 0.0, "mic_bitcrush": 0.0, "mic_echo": 0.0, "mic_chorus": 0.0, "mic_autotune": 0.0}
    if p == "clean":
        pass
    elif p == "studio_reverb":
        base.update({"mic_reverb": 0.38, "mic_drive": 0.05})
    elif p == "hamam":
        base.update({"mic_reverb": 0.88, "mic_pitch_semi": -0.5, "mic_echo": 0.25})
    elif p == "radio":
        base.update({"mic_reverb": 0.08, "mic_drive": 0.55, "mic_bitcrush": 0.12})
    elif p == "toaster":
        base.update({"mic_drive": 0.65, "mic_bitcrush": 0.82})
    elif p == "robot":
        base.update({"mic_reverb": 0.22, "mic_pitch_semi": -2.0, "mic_drive": 0.25, "mic_robot": 0.88, "mic_bitcrush": 0.15})
    elif p == "deep":
        base.update({"mic_reverb": 0.20, "mic_pitch_semi": -4.5, "mic_drive": 0.15})
    elif p == "chipmunk":
        base.update({"mic_reverb": 0.10, "mic_pitch_semi": 5.5})
    elif p == "demon":
        base.update({"mic_reverb": 0.55, "mic_pitch_semi": -6.5, "mic_drive": 0.45, "mic_chorus": 0.65})
    elif p == "helium":
        base.update({"mic_reverb": 0.10, "mic_pitch_semi": 8.0})
    elif p == "cave":
        base.update({"mic_reverb": 0.92, "mic_echo": 0.75})
    elif p == "megaphone":
        base.update({"mic_drive": 0.72, "mic_echo": 0.25, "mic_reverb": 0.15})
    elif p == "alien":
        base.update({"mic_reverb": 0.30, "mic_pitch_semi": 3.5, "mic_robot": 0.75, "mic_chorus": 0.70})
    elif p == "stadium":
        base.update({"mic_reverb": 0.65, "mic_echo": 0.85})
    elif p == "darth_vader":
        base.update({"mic_pitch_semi": -5.5, "mic_robot": 0.35, "mic_drive": 0.32, "mic_reverb": 0.28})
    elif p == "ghost":
        base.update({"mic_pitch_semi": -1.5, "mic_reverb": 0.95, "mic_echo": 0.78, "mic_chorus": 0.82})
    elif p == "telephone":
        base.update({"mic_drive": 0.18, "mic_bitcrush": 0.10})
    elif p == "giant":
        base.update({"mic_pitch_semi": -9.0, "mic_reverb": 0.65, "mic_echo": 0.45, "mic_chorus": 0.30})
    elif p == "cyberpunk":
        base.update({"mic_bitcrush": 0.55, "mic_robot": 0.55, "mic_drive": 0.35, "mic_echo": 0.20})
    elif p == "podcast":
        base.update({"mic_reverb": 0.06})
    elif p == "autotune":
        base.update({"mic_autotune": 0.92, "mic_reverb": 0.26, "mic_echo": 0.14})
    config.update(base)
    save_config()


def apply_music_preset(preset_name: str):
    p = (preset_name or "clean").lower()
    config["music_fx_preset"] = p
    base = {"music_pitch_semi": 0.0, "music_reverb": 0.0, "music_bass": 0.0, "music_lowpass": 0.0, "music_8d": 0.0}
    if p == "clean":
        pass
    elif p == "slowed_reverb":
        base.update({"music_pitch_semi": -2.5, "music_reverb": 0.62, "music_bass": 0.25})
    elif p == "nightcore":
        base.update({"music_pitch_semi": 3.5, "music_reverb": 0.12})
    elif p == "bass_boost":
        base.update({"music_bass": 0.85})
    elif p == "underwater":
        base.update({"music_lowpass": 0.82, "music_reverb": 0.45})
    elif p == "8d_audio":
        base.update({"music_8d": 0.90, "music_reverb": 0.32})
    elif p == "lofi_radio":
        base.update({"music_pitch_semi": -1.0, "music_reverb": 0.22, "music_lowpass": 0.48})
    elif p == "concert":
        base.update({"music_reverb": 0.78, "music_bass": 0.30})
    elif p == "vaporwave":
        base.update({"music_pitch_semi": -3.5, "music_reverb": 0.72, "music_lowpass": 0.35, "music_8d": 0.35})
    elif p == "club_outside":
        base.update({"music_bass": 0.95, "music_lowpass": 0.88, "music_reverb": 0.30})
    elif p == "phaser_trip":
        base.update({"music_8d": 0.65, "music_reverb": 0.45})
    elif p == "earrape_bass":
        base.update({"music_bass": 1.0})
    elif p == "telephone_music":
        base.update({"music_reverb": 0.12})
    elif p == "cathedral":
        base.update({"music_pitch_semi": -1.0, "music_reverb": 0.95, "music_bass": 0.40, "music_8d": 0.40})
    config.update(base)
    save_config()


def get_spotify_client():
    global _spotify_client, music_status_text
    if spotipy is None or SpotifyOAuth is None:
        return None
    if _spotify_client is not None:
        return _spotify_client
    client_id = (os.environ.get("SPOTIFY_CLIENT_ID") or config.get("spotify_client_id") or SPOTIFY_CLIENT_ID or "").strip()
    client_secret = (os.environ.get("SPOTIFY_CLIENT_SECRET") or config.get("spotify_client_secret") or SPOTIFY_CLIENT_SECRET or "").strip()
    redirect_uri = (os.environ.get("SPOTIFY_REDIRECT_URI") or config.get("spotify_redirect_uri") or SPOTIFY_REDIRECT_URI or "http://127.0.0.1:8888/callback").strip()
    if not client_id or not client_secret:
        music_status_text = "Spotify credentials not set (config.json / env)"
        return None
    try:
        auth_manager = SpotifyOAuth(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            scope=SPOTIFY_SCOPE,
            cache_path=SPOTIFY_CACHE_PATH,
            open_browser=True,
        )
        _spotify_client = spotipy.Spotify(auth_manager=auth_manager)
        return _spotify_client
    except Exception as e:
        music_status_text = f"Spotify bağlantı hatası: {e}"
        return None


def stop_music_stream(clear_track_id=False):
    global current_music_proc, current_music_title, current_music_artist, current_music_art
    global current_music_track_id, current_music_duration, current_music_pos, music_paused, music_session_id
    with music_proc_lock:
        music_session_id += 1
        music_stop_event.set()
        deck_state["A"] = "stopped"
        proc = current_music_proc
        current_music_proc = None
    if proc is not None:
        try:
            proc.terminate()
            proc.wait(timeout=0.6)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    while not music_pcm_queue.empty():
        try:
            music_pcm_queue.get_nowait()
        except queue.Empty:
            break
    music_paused = False
    if clear_track_id:
        current_music_track_id = ""
        current_music_title = ""
        current_music_artist = ""
        current_music_art = ""
        current_music_duration = 0.0
        current_music_pos = 0.0


def play_next_in_list(step=1):
    if step >= 1 and play_queue:
        nxt = play_queue.pop(0)
        q = f"{nxt.get('artist','')} - {nxt.get('title','')} audio".strip(" -")
        return start_music_stream(
            q,
            track_key=nxt.get("id") or q,
            initial_pos_sec=0.0,
            title=nxt.get("title", ""),
            artist=nxt.get("artist", ""),
            art=nxt.get("art", ""),
            duration=float(nxt.get("duration") or 0.0),
            direct_url=nxt.get("url", ""),
        )
    if not track_list:
        return False
    if config.get("shuffle_mode", False) and len(track_list) > 1:
        c=[i for i,t in enumerate(track_list) if t.get("title") != current_music_title]
        ni=random.choice(c) if c else 0
    else:
        ci=next((i for i,t in enumerate(track_list) if t.get("id")==current_music_track_id or t.get("title")==current_music_title), -1)
        ni=(ci+step)%len(track_list)
    nxt=track_list[ni]
    q=f"{nxt.get('artist','')} - {nxt.get('title','')} audio".strip(" -")
    return start_music_stream(q, track_key=nxt.get("id") or q, initial_pos_sec=0.0, title=nxt.get("title",""), artist=nxt.get("artist",""), art=nxt.get("art",""), duration=float(nxt.get("duration") or 0.0), direct_url=nxt.get("url",""))

def _sanitize_media_url(raw: str) -> str:
    """Allow only http(s):// URLs and block CLI flag injection (leading '-')."""
    s = str(raw or "").strip()
    if not s or s.startswith("-"):
        return ""
    low = s.lower()
    if low.startswith("http://") or low.startswith("https://"):
        return s
    return ""


def _pump_deck_audio(targets, start_sec, duration, is_active, is_paused, q, proc_lock, set_proc, on_resolved, on_playing, label):
    """yt-dlp + ffmpeg -> PCM kuyruğu. Akış erken koparsa tampon çalmaya devam ederken
    kaldığı saniyeden yeniden bağlanır. (ses_geldi, doğal_bitiş) döndürür."""
    bytes_per_block = FRAMES * 2 * 4
    block_sec = FRAMES / float(SAMPLE_RATE)
    produced = max(0.0, float(start_sec))
    pending = list(targets)
    got_audio = False
    cached_url = ""      # kopmada önce aynı URL denenir, yt-dlp her seferinde beklenmez
    attempts = 0         # son sağlam sesten beri üst üste deneme
    empty_ends = 0       # hatasız ama boş dönen deneme: şarkı gerçekten bitmiş
    lost_at = 0.0

    def _retry(target):
        nonlocal attempts, lost_at
        attempts += 1
        lost_at = lost_at or time.monotonic()
        if time.monotonic() - lost_at > 60.0:
            return False
        pending.insert(0, target)
        retry_at = time.monotonic() + 1.0
        while is_active() and time.monotonic() < retry_at:
            time.sleep(0.05)
        return is_active()

    while pending and is_active():
        target = pending.pop(0)
        if not cached_url or attempts % 4 == 3:
            cached_url = ""
            try:
                res = subprocess.run(
                    [YT_DLP_BIN, "-f", "ba[ext=webm]/ba[ext=m4a]/bestaudio/best", "-g",
                     "--no-playlist", "--no-warnings", "--quiet", "--", target],
                    capture_output=True, text=True, timeout=18,
                )
                if res.returncode == 0:
                    cached_url = next(iter((res.stdout or "").strip().splitlines()), "")
                elif res.stderr:
                    print(f"[yt-dlp] {target}: {res.stderr.strip()}", flush=True)
            except subprocess.TimeoutExpired:
                print(f"[yt-dlp] {target}: zaman aşımı", flush=True)
            if not is_active():
                return got_audio, False
            if not cached_url:
                if got_audio and not _retry(target):
                    break
                continue

        if not got_audio:
            on_resolved(produced)
        ff_cmd = [
            FFMPEG_BIN, "-v", "error",
            # Yeniden bağlanmayı biz yapıyoruz: ffmpeg'in -reconnect'i gittikçe uzun bekliyor
            # ve pes edince sesten ~2 sn atlıyor. Donan bağlantı 8 sn'de bırakılır (tampon 30 sn).
            "-rw_timeout", "8000000",
        ]
        if produced > 0.8 or got_audio:
            ff_cmd.extend(["-ss", f"{produced:.3f}"])
        ff_cmd.extend(["-i", cached_url, "-vn", "-f", "f32le", "-ac", "2", "-ar", str(SAMPLE_RATE), "-"])
        proc = subprocess.Popen(ff_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        err_tail: deque = deque(maxlen=5)

        def _drain(pipe=proc.stderr, tail=err_tail):
            # stderr okunmazsa pipe dolup ffmpeg'i kilitleyebilir
            for line in iter(pipe.readline, b""):
                tail.append(line.decode("utf-8", errors="ignore").strip())

        drain_th = threading.Thread(target=_drain, daemon=True)
        drain_th.start()
        with proc_lock:
            if not is_active():
                proc.terminate()
                return got_audio, False
            set_proc(proc, None)
        blocks = 0
        try:
            while is_active():
                raw = proc.stdout.read(bytes_per_block)
                if not raw or len(raw) < bytes_per_block:
                    try:
                        proc.wait(timeout=1.0)  # hata mesajını yazmasına izin ver
                    except subprocess.TimeoutExpired:
                        pass
                    break
                arr = np.frombuffer(raw, dtype=np.float32).reshape(FRAMES, 2).copy()
                # Backpressure: tampon dolunca bekle, paket atma!
                while is_active():
                    if is_paused():
                        time.sleep(0.05)
                        continue
                    # Kilit: durdurma ile yarışıp eski akışın bloğunu yeni parçanın tamponuna sızdırma
                    with proc_lock:
                        if not is_active():
                            break
                        try:
                            q.put_nowait(arr)
                            break
                        except queue.Full:
                            pass
                    time.sleep(0.05)
                if not is_active():
                    break
                blocks += 1
                produced += block_sec
                if not got_audio:
                    got_audio = True
                    on_playing()
        finally:
            try:
                proc.terminate()
            except Exception:
                pass
        if not is_active():
            with proc_lock:
                set_proc(None, proc)
            return got_audio, False
        drain_th.join(timeout=0.5)
        err_txt = " | ".join(err_tail)
        if err_txt:
            print(f"[ffmpeg] {label}: {err_txt}", flush=True)
        if blocks * block_sec > 1.0:
            attempts, empty_ends, lost_at = 0, 0, 0.0
        # Hiç ses gelmediyse her hata bağlantı hatasıdır; geldiyse yalnız bilinen kopma mesajları
        net_error = bool(err_txt) if not blocks else any(
            k in err_txt for k in ("prematurely", "Input/output", "onnection", "timed out")
        )
        if "403" in err_txt or "410" in err_txt:
            cached_url = ""  # süresi dolmuş adres: yt-dlp'den yenisini al
        if not blocks and not net_error:
            empty_ends += 1
        short = duration > 15.0 and produced < duration - 8.0
        if got_audio and (net_error or short) and empty_ends < 2:
            if not attempts:
                log_engine(f"{label}: akış {produced:.0f}. saniyede koptu, yeniden bağlanılıyor")
            if _retry(target):
                continue
        if not got_audio:
            cached_url = ""
        with proc_lock:
            set_proc(None, proc)
        if got_audio:
            return True, is_active()
    return got_audio, got_audio and is_active()


def start_music_stream(query_text, track_key="", initial_pos_sec=0.0, title="", artist="", art="", duration=0.0, direct_url="", hold=False):
    global current_music_title, current_music_artist, current_music_art
    global current_music_track_id, current_music_query, current_music_duration, current_music_pos
    global music_status_text, music_paused, music_session_id

    q = (query_text or "").strip()
    if not q and not direct_url:
        return False

    stop_music_stream(clear_track_id=False)
    with music_proc_lock:
        music_session_id += 1
        my_session = music_session_id
        music_stop_event.clear()
        deck_state["A"], deck_hold["A"] = "loading", hold

    music_paused = False
    current_music_track_id = track_key or direct_url or q
    current_music_query = direct_url or q
    current_music_title = title or q.replace(" audio", "")
    current_music_artist = artist
    current_music_art = art
    current_music_duration = float(duration or 0.0)
    current_music_pos = float(initial_pos_sec or 0.0)
    music_status_text = f"Açılıyor: {current_music_title}"

    def _is_active():
        return (not stop_event.is_set()) and (not music_stop_event.is_set()) and (music_session_id == my_session)

    def _set_proc(new, old):
        global current_music_proc
        if new is not None or current_music_proc is old:
            current_music_proc = new

    def _on_resolved(sec):
        global current_music_pos
        current_music_pos = sec

    def _on_playing():
        global music_status_text
        music_status_text = f"Çalıyor • {current_music_title}"

    def _stream_worker():
        global music_status_text
        got_audio = finished_naturally = False
        try:
            safe_direct = _sanitize_media_url(direct_url)
            targets = [safe_direct] if safe_direct else [f"ytsearch1:{q}", f"scsearch1:{q}"]
            got_audio, finished_naturally = _pump_deck_audio(
                targets, initial_pos_sec, current_music_duration, _is_active, lambda: music_paused and not deck_hold["A"],
                music_pcm_queue, music_proc_lock, _set_proc, _on_resolved, _on_playing, "Deck A",
            )
            if not got_audio and _is_active():
                music_status_text = "Ses akışı bulunamadı"
        except Exception as e:
            if _is_active():
                music_status_text = f"Akış hatası: {e}"
                print(f"[stream] hata: {e}", flush=True)
        with music_proc_lock:
            if _is_active():
                deck_state["A"] = "done" if got_audio else "failed"

        if not finished_naturally or not _is_active():
            return

        # Tampondaki son ses bloklarının bitmesini bekle
        while _is_active() and not music_pcm_queue.empty():
            time.sleep(0.08)
        if not _is_active():
            return

        if automix_active:
            return  # sıradaki parçayı Auto-Mix seçer
        if play_queue or (config.get("autoplay_next", True) and len(track_list) > 1):
            play_next_in_list(1)

    threading.Thread(target=_stream_worker, daemon=True).start()
    return True


def stop_deck_b_stream(clear_info=False):
    global deck_b_proc, deck_b_title, deck_b_artist, deck_b_art
    global deck_b_duration, deck_b_pos, deck_b_paused, deck_b_session_id, deck_b_status
    with deck_b_proc_lock:
        deck_b_session_id += 1
        deck_b_stop_event.set()
        deck_state["B"] = "stopped"
        proc = deck_b_proc
        deck_b_proc = None
    if proc is not None:
        try:
            proc.terminate()
            proc.wait(timeout=0.6)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    while not deck_b_pcm_queue.empty():
        try:
            deck_b_pcm_queue.get_nowait()
        except queue.Empty:
            break
    deck_b_paused = False
    if clear_info:
        deck_b_title = ""
        deck_b_artist = ""
        deck_b_art = ""
        deck_b_duration = 0.0
        deck_b_pos = 0.0
        deck_b_status = "Hazır"


def start_deck_b_stream(query_text, initial_pos_sec=0.0, title="", artist="", art="", duration=0.0, direct_url="", hold=False):
    global deck_b_query, deck_b_title, deck_b_artist, deck_b_art
    global deck_b_duration, deck_b_pos, deck_b_paused, deck_b_status, deck_b_session_id

    q = (query_text or "").strip()
    if not q and not direct_url:
        return False

    stop_deck_b_stream(clear_info=False)
    with deck_b_proc_lock:
        deck_b_session_id += 1
        my_session = deck_b_session_id
        deck_b_stop_event.clear()
        deck_state["B"], deck_hold["B"] = "loading", hold

    deck_b_paused = False
    deck_b_query = direct_url or q
    deck_b_title = title or q.replace(" audio", "")
    deck_b_artist = artist
    deck_b_art = art
    deck_b_duration = float(duration or 0.0)
    deck_b_pos = float(initial_pos_sec or 0.0)
    deck_b_status = f"Açılıyor: {deck_b_title}"

    def _is_active():
        return (not stop_event.is_set()) and (not deck_b_stop_event.is_set()) and (deck_b_session_id == my_session)

    def _set_proc(new, old):
        global deck_b_proc
        if new is not None or deck_b_proc is old:
            deck_b_proc = new

    def _on_resolved(sec):
        global deck_b_pos
        deck_b_pos = sec

    def _on_playing():
        global deck_b_status
        deck_b_status = f"Çalıyor • {deck_b_title}"

    def _worker():
        global deck_b_status
        got_audio = False
        try:
            safe_direct = _sanitize_media_url(direct_url)
            targets = [safe_direct] if safe_direct else [f"ytsearch1:{q}", f"scsearch1:{q}"]
            got_audio, _ = _pump_deck_audio(
                targets, initial_pos_sec, deck_b_duration, _is_active, lambda: deck_b_paused and not deck_hold["B"],
                deck_b_pcm_queue, deck_b_proc_lock, _set_proc, _on_resolved, _on_playing, "Deck B",
            )
            if not got_audio and _is_active():
                deck_b_status = "Ses akışı bulunamadı"
        except Exception as e:
            if _is_active():
                deck_b_status = f"Akış hatası: {e}"
                print(f"[deck_b] hata: {e}", flush=True)
        with deck_b_proc_lock:
            if _is_active():
                deck_state["B"] = "done" if got_audio else "failed"

    threading.Thread(target=_worker, daemon=True).start()
    return True


_changelog_cache = {"mtime": -1.0, "text": ""}


def _read_changelog():
    try:
        p = os.path.join(BASE_DIR, "CHANGELOG.md")
        if os.path.exists(p):
            mt = os.path.getmtime(p)
            if mt != _changelog_cache["mtime"]:
                with open(p, encoding="utf-8", errors="ignore") as f:
                    _changelog_cache["text"] = f.read()
                _changelog_cache["mtime"] = mt
            return _changelog_cache["text"]
    except Exception:
        pass
    return ""


def search_tracks(query):
    global track_list, music_status_text, active_list_title, view_mode
    q = (query or "").strip()
    if not q:
        return []
    music_status_text = f"Spotify'da aranıyor: {q}..."
    sp = get_spotify_client()
    if sp is not None:
        try:
            res = sp.search(q=q, type="track", limit=10)
            items = (res.get("tracks") or {}).get("items") or []
            out = _extract_spotify_tracks(items)
            if out:
                track_list = out
                active_list_title = f"Spotify Arama: {q}"
                view_mode = "tracks"
                music_status_text = f"Spotify: {len(out)} şarkı bulundu"
                return out
        except Exception as e:
            print(f"Spotify search fallback ({q}): {e}", flush=True)
    try:
        cmd = [
            YT_DLP_BIN,
            "--dump-single-json",
            "--flat-playlist",
            "--no-warnings",
            "--quiet",
            "--",
            f"ytsearch10:{q}",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if res.returncode != 0 or not res.stdout:
            music_status_text = "Arama sonucu bulunamadı"
            return []
        data = json.loads(res.stdout)
        entries = data.get("entries") or []
        out = []
        for e in entries:
            vid = e.get("id") or ""
            url = e.get("url") or (f"https://www.youtube.com/watch?v={vid}" if vid else "")
            if not url:
                continue
            thumbs = e.get("thumbnails") or []
            art = thumbs[-1]["url"] if thumbs else (f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else "")
            out.append({
                "id": vid or url,
                "title": e.get("title") or q,
                "artist": e.get("uploader") or e.get("channel") or "Audio",
                "duration": float(e.get("duration") or 0),
                "art": art,
                "url": url,
            })
        track_list = out
        active_list_title = f"Arama: {q}"
        view_mode = "tracks"
        music_status_text = f"{len(out)} şarkı bulundu"
        return out
    except Exception as e:
        music_status_text = f"Arama hatası: {e}"
        return []


def _extract_spotify_tracks(items):
    out=[]
    for it in items or []:
        if not isinstance(it,dict): continue
        tr=it.get("item") if isinstance(it.get("item"),dict) else (it.get("track") if isinstance(it.get("track"),dict) else it)
        if not isinstance(tr,dict): continue
        title=(tr.get("name") or "").strip()
        if not title: continue
        tid=tr.get("id") or ""
        artists=", ".join(a.get("name","") for a in (tr.get("artists") or []) if isinstance(a,dict) and a.get("name"))
        dur=round(float(tr.get("duration_ms") or 0.0)/1000.0,1)
        album=tr.get("album") if isinstance(tr.get("album"),dict) else {}
        imgs=album.get("images") or tr.get("images") or []
        art=imgs[0].get("url","") if imgs and isinstance(imgs[0],dict) else ""
        out.append({"id":tid or title,"uri":tr.get("uri") or (f"spotify:track:{tid}" if tid else ""),"title":title,"artist":artists,"duration":dur,"art":art,"url":""})
    return out

def load_spotify_liked():
    global track_list, music_status_text, active_list_title, view_mode
    sp = get_spotify_client()
    if sp is None:
        music_status_text = "Spotify bağlı değil"
        return []
    try:
        items_all = []
        for offset in (0, 50, 100, 150):
            res = sp.current_user_saved_tracks(limit=50, offset=offset)
            batch = res.get("items") or []
            items_all.extend(batch)
            if len(batch) < 50:
                break
        track_list = _extract_spotify_tracks(items_all)
        active_list_title = "Spotify Beğenilen Şarkılar"
        view_mode = "tracks"
        music_status_text = f"Beğenilenler yüklendi ({len(track_list)} parça)"
        return track_list
    except Exception as e:
        music_status_text = f"Spotify liste hatası: {e}"
        return []


def load_spotify_playlists():
    global playlists, music_status_text, view_mode
    sp = get_spotify_client()
    if sp is None:
        music_status_text = "Spotify bağlı değil"
        return []
    try:
        res = sp.current_user_playlists(limit=50)
        out = []
        for pl in res.get("items", []):
            if not pl:
                continue
            imgs = pl.get("images") or []
            tr_info = pl.get("tracks") or pl.get("items") or {}
            cnt = int(tr_info.get("total") or 0) if isinstance(tr_info, dict) else 0
            owner = (pl.get("owner") or {}).get("display_name") or ""
            out.append({
                "id": pl.get("id") or "",
                "name": pl.get("name") or "Playlist",
                "owner": owner,
                "count": cnt,
                "art": imgs[0]["url"] if imgs else "",
            })
        playlists = out
        view_mode = "playlists"
        music_status_text = f"{len(out)} playlist listelendi"
        return out
    except Exception as e:
        music_status_text = f"Playlist hatası: {e}"
        return []


def load_playlist_tracks(playlist_id, playlist_name="Playlist", playlist_art=""):
    global track_list, music_status_text, active_list_title, view_mode, active_playlist_info
    sp = get_spotify_client()
    if sp is None:
        music_status_text = "Spotify bağlı değil"
        return []
    if not playlist_id:
        music_status_text = "Playlist ID bulunamadı"
        return []
    music_status_text = f"Açılıyor: {playlist_name}..."
    last_err = None
    try:
        items_all = []
        offset = 0
        while offset < 1000:
            res = None
            try:
                res = sp._get(f"playlists/{playlist_id}/items", limit=100, offset=offset)
            except Exception as e1:
                last_err = e1
                try:
                    res = sp.playlist_items(playlist_id, limit=100, offset=offset)
                except Exception as e2:
                    last_err = e2
                    res = None
            if not isinstance(res, dict):
                break
            batch = res.get("items") or []
            if not batch:
                break
            items_all.extend(batch)
            if len(batch) < 100 and not res.get("next"):
                break
            offset += len(batch)

        if not items_all:
            try:
                pl_obj = sp._get(f"playlists/{playlist_id}")
                if isinstance(pl_obj, dict):
                    tr_root = pl_obj.get("items") or pl_obj.get("tracks") or {}
                    if isinstance(tr_root, dict):
                        items_all = tr_root.get("items") or []
                    elif isinstance(tr_root, list):
                        items_all = tr_root
            except Exception as e3:
                last_err = e3

        extracted = _extract_spotify_tracks(items_all)
        track_list = extracted
        active_list_title = playlist_name
        view_mode = "playlist_detail"
        active_playlist_info = {
            "id": playlist_id,
            "name": playlist_name,
            "art": playlist_art,
            "count": len(extracted),
        }
        if not extracted and last_err is not None:
            music_status_text = f"Playlist hatası ({playlist_name}): {last_err}"
        else:
            music_status_text = f"{playlist_name} • {len(extracted)} parça"
        return track_list
    except Exception as e:
        music_status_text = f"Playlist hatası ({playlist_name}): {e}"
        return []


_durations_cache = {"sig": None, "data": {}}
update_info = {
    "current": APP_VERSION,
    "latest": APP_VERSION,
    "update_available": False,
    "release_url": f"https://github.com/{GITHUB_REPO}/releases/latest",
    "checking": False,
    "updating": False,
    "message": "",
}


def _parse_ver(v: str):
    parts = []
    for p in (v or "0").lstrip("vV").split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def check_github_update(async_mode=True):
    def _worker():
        update_info["checking"] = True
        update_info["message"] = ""
        try:
            req = urllib.request.Request(
                f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest",
                headers={"User-Agent": f"byk1lla-soundpad-studio/{APP_VERSION}", "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            tag = (data.get("tag_name") or "").strip()
            latest = tag.lstrip("vV") or APP_VERSION
            update_info["latest"] = latest
            update_info["release_url"] = data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases/latest"
            update_info["update_available"] = _parse_ver(latest) > _parse_ver(APP_VERSION)
            update_info["message"] = (
                f"Update available: v{latest}" if update_info["update_available"] else f"Up to date (v{APP_VERSION})"
            )
        except Exception as e:
            update_info["message"] = f"Check failed: {e}"
        finally:
            update_info["checking"] = False

    if async_mode:
        threading.Thread(target=_worker, daemon=True).start()
    else:
        _worker()


def apply_github_update():
    def _worker():
        with state_lock:
            update_info["updating"] = True
        prev_head = None
        try:
            git_bin = shutil.which("git")
            if not (os.path.isdir(os.path.join(BASE_DIR, ".git")) and git_bin):
                with state_lock:
                    update_info["message"] = "Open GitHub Releases to download latest ZIP."
                return

            head_res = subprocess.run([git_bin, "rev-parse", "HEAD"], cwd=BASE_DIR, capture_output=True, text=True, timeout=10)
            if head_res.returncode == 0:
                prev_head = (head_res.stdout or "").strip()

            with state_lock:
                update_info["message"] = "Pulling latest code from GitHub..."
            res = subprocess.run([git_bin, "pull", "--ff-only", "origin", "main"], cwd=BASE_DIR, capture_output=True, text=True, timeout=30)
            if res.returncode != 0:
                with state_lock:
                    update_info["message"] = f"Git pull failed: {(res.stderr or res.stdout).strip()[:140]}"
                return

            # Verify pulled engine_server.py compiles before restarting
            py_chk = subprocess.run([sys.executable, "-m", "py_compile", os.path.abspath(__file__)], capture_output=True, text=True, timeout=15)
            if py_chk.returncode != 0:
                if prev_head:
                    subprocess.run([git_bin, "reset", "--keep", prev_head], cwd=BASE_DIR, capture_output=True, timeout=15)
                with state_lock:
                    update_info["message"] = "Update rolled back: Python syntax check failed."
                return

            with state_lock:
                update_info["message"] = "Installing Python packages..."
            deps = subprocess.run([sys.executable, os.path.join(BASE_DIR, "ensure_deps.py")], cwd=BASE_DIR, capture_output=True, text=True, timeout=620)
            if deps.returncode != 0:
                log_engine(f"Güncelleme geri alındı, pip: {(deps.stderr or deps.stdout).strip()[-400:]}")
                if prev_head:
                    subprocess.run([git_bin, "reset", "--keep", prev_head], cwd=BASE_DIR, capture_output=True, timeout=15)
                with state_lock:
                    update_info["message"] = "Update rolled back: Python packages could not be installed."
                return

            if PLATFORM_NAME == "macos" and shutil.which("swiftc"):
                app_bin = os.path.expanduser("~/Applications/byk1lla Soundpad Studio.app/Contents/MacOS/SoundpadStudio")
                swift_src = os.path.join(BASE_DIR, "SwiftApp", "SoundpadStudio.swift")
                if os.path.exists(swift_src) and os.path.isdir(os.path.dirname(app_bin)):
                    with state_lock:
                        update_info["message"] = "Recompiling macOS app..."
                    new_bin = app_bin + ".new"
                    comp = subprocess.run(
                        ["swiftc", "-O", "-framework", "MediaPlayer", swift_src, "-o", new_bin],
                        capture_output=True, text=True, timeout=120,
                    )
                    if comp.returncode != 0 or not os.path.exists(new_bin):
                        try:
                            if os.path.exists(new_bin):
                                os.unlink(new_bin)
                        except OSError:
                            pass
                        if prev_head:
                            subprocess.run([git_bin, "reset", "--keep", prev_head], cwd=BASE_DIR, capture_output=True, timeout=15)
                        with state_lock:
                            update_info["message"] = "Update rolled back: Swift compilation failed."
                        return
                    try:
                        os.replace(new_bin, app_bin)
                        if os.path.exists(app_bin + ".bak"):  # eski sürümlerin bıraktığı yedek imzayı geçersiz kılar
                            os.remove(app_bin + ".bak")
                    except OSError as e:
                        with state_lock:
                            update_info["message"] = f"Binary swap failed: {e}"
                        return
                    # Binary değişince paketin imzası bozulur; ad-hoc imzayı yenile
                    sign = subprocess.run(["codesign", "--force", "--sign", "-", os.path.dirname(os.path.dirname(os.path.dirname(app_bin)))], capture_output=True, text=True, timeout=60)
                    if sign.returncode != 0:
                        log_engine(f"Uygulama imzalanamadı: {sign.stderr.strip()}")

            with state_lock:
                update_info["message"] = "Updated! Restarting engine..."
            _restart_engine_process()
        except Exception as e:
            if prev_head and shutil.which("git"):
                try:
                    subprocess.run([shutil.which("git"), "reset", "--keep", prev_head], cwd=BASE_DIR, capture_output=True, timeout=15)
                except Exception:
                    pass
            with state_lock:
                update_info["message"] = f"Update error: {e}"
        finally:
            with state_lock:
                update_info["updating"] = False

    threading.Thread(target=_worker, daemon=True).start()


def log_engine(msg: str):
    try:
        print(f"[engine] {msg}", flush=True)
    except Exception:
        pass


def _get_engine_logs(nlines=25):
    try:
        with open(LOG_PATH, encoding="utf-8", errors="ignore") as f:
            return "".join(f.readlines()[-nlines:])
    except Exception as e:
        return str(e)


_http_server = None


def _restart_engine_process():
    """Safe, shell-free engine restart: closes streams and spawns a fresh detached process."""
    def _run():
        time.sleep(0.35)
        py_bin = sys.executable or os.path.expanduser("~/soundpad/.venv/bin/python3")
        script = os.path.abspath(__file__)
        stop_event.set()
        stop_music_stream(clear_track_id=False)
        stop_deck_b_stream(clear_info=False)
        if _http_server is not None:
            try:
                _http_server.shutdown()
                _http_server.server_close()
            except Exception:
                pass
        try:
            log_f = open(LOG_PATH, "a", encoding="utf-8")
        except OSError:
            log_f = subprocess.DEVNULL
        kwargs = {"stdout": log_f, "stderr": log_f, "stdin": subprocess.DEVNULL, "cwd": BASE_DIR}
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen([py_bin, "-u", script], **kwargs)
        os._exit(0)
    threading.Thread(target=_run, daemon=True).start()


VIRTUAL_CABLE_KEYWORDS = (
    "blackhole", "cable input", "cable output", "vb-audio", "vb-cable",
    "voicemeeter", "soundpad_send", "soundflower", "loopback", "virtual",
)


def _is_virtual_name(name: str) -> bool:
    low = (name or "").lower()
    return any(k in low for k in VIRTUAL_CABLE_KEYWORDS)


def ensure_linux_virtual_sink():
    if PLATFORM_NAME != "linux":
        return False
    pactl = shutil.which("pactl")
    if not pactl:
        return False
    try:
        res = subprocess.run([pactl, "list", "short", "sinks"], capture_output=True, text=True, timeout=4)
        if "soundpad_send" in (res.stdout or ""):
            return True
        subprocess.run(
            [
                pactl, "load-module", "module-null-sink",
                "sink_name=soundpad_send",
                "sink_properties=device.description=Soundpad_SEND",
                "rate=44100", "channels=2",
            ],
            capture_output=True, text=True, timeout=4,
        )
        return True
    except Exception as e:
        print(f"[linux] pactl virtual sink oluşturulamadı: {e}", flush=True)
        return False


_devices_cache = {"ts": 0.0, "data": None}


def enumerate_devices(force: bool = False):
    now = time.time()
    if not force and _devices_cache["data"] is not None and (now - _devices_cache["ts"]) < 4.0:
        return _devices_cache["data"]
    inputs = []
    outputs = []
    try:
        hostapis = sd.query_hostapis()
        devs = sd.query_devices()
        for idx, d in enumerate(devs):
            ha_idx = int(d.get("hostapi", 0))
            ha_name = hostapis[ha_idx].get("name", "") if 0 <= ha_idx < len(hostapis) else ""
            # Windows'ta WDM-KS çoğu zaman açılamaz (Unanticipated host error) — filtrele
            if PLATFORM_NAME == "windows" and "wdm-ks" in ha_name.lower():
                continue
            name = d.get("name", f"Device {idx}")
            display_name = f"{name} ({ha_name})" if PLATFORM_NAME == "windows" and ha_name else name
            max_in = int(d.get("max_input_channels", 0))
            max_out = int(d.get("max_output_channels", 0))
            if max_in > 0:
                inputs.append({"index": idx, "name": display_name, "channels": max_in, "hostapi": ha_name})
            if max_out > 0:
                outputs.append({"index": idx, "name": display_name, "channels": max_out, "hostapi": ha_name})
    except Exception as e:
        print("Cihazlar okunamadı:", e, flush=True)
    res = {"inputs": inputs, "outputs": outputs}
    _devices_cache["ts"] = time.time()
    _devices_cache["data"] = res
    return res


def _find_virtual_cable(outputs):
    # Öncelik sırası: platforma en uygun sanal kablo
    prefs = (
        ("blackhole", "loopback", "soundflower") if PLATFORM_NAME == "macos"
        else ("cable input", "vb-audio", "voicemeeter") if PLATFORM_NAME == "windows"
        else ("soundpad_send", "virtual", "null")
    )
    for kw in prefs:
        for d in outputs:
            if kw in d["name"].lower():
                # Windows'ta WASAPI / DirectSound önceliklendir
                if PLATFORM_NAME == "windows" and "wasapi" in d.get("hostapi", "").lower():
                    return d
        for d in outputs:
            if kw in d["name"].lower():
                return d
    return None


DEVICE_KINDS = {"out_device": "outputs", "send_device": "outputs", "mic_device": "inputs", "bh_device": "inputs"}


def _coreaudio_devices():
    """macOS ses cihazları: (ad, kalıcı kimlik, giriş mi, çıkış mı). Bluetooth'ta kimlik MAC adresidir."""
    if PLATFORM_NAME != "macos":
        return []
    import ctypes
    try:
        ca = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
        cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
        cf.CFRelease.argtypes = [ctypes.c_void_p]

        def prop(obj, selector, scope="glob", out=None):
            """out verilmezse yalnız verinin boyutunu döndürür."""
            addr = (ctypes.c_uint32 * 3)(*(int.from_bytes(c.encode(), "big") for c in (selector, scope)), 0)
            size = ctypes.c_uint32(ctypes.sizeof(out) if out is not None else 0)
            if out is None:
                err = ca.AudioObjectGetPropertyDataSize(obj, addr, 0, None, ctypes.byref(size))
            else:
                err = ca.AudioObjectGetPropertyData(obj, addr, 0, None, ctypes.byref(size), ctypes.byref(out))
            if err:
                raise OSError(f"CoreAudio {selector}: {err}")
            return size.value

        def text(obj, selector):
            ref = ctypes.c_void_p()
            prop(obj, selector, out=ref)
            buf = ctypes.create_string_buffer(1024)
            cf.CFStringGetCString(ref, buf, len(buf), 0x08000100)  # UTF-8
            cf.CFRelease(ref)
            return buf.value.decode("utf-8", "replace")

        ids = (ctypes.c_uint32 * (prop(1, "dev#") // 4))()
        count = prop(1, "dev#", out=ids) // 4
        return [(text(i, "lnam"), text(i, "uid "), prop(i, "stm#", "inpt") > 0, prop(i, "stm#", "outp") > 0) for i in ids[:count]]
    except Exception as e:
        log_engine(f"[audio] cihaz kimlikleri okunamadı, adlar kullanılacak: {e}")
        return []


def _device_uids(devs):
    """{(tür, numara): kalıcı kimlik}. PortAudio kimliği vermez; aynı adlı cihazlar sırayla eşlenir."""
    res = {}
    core = _coreaudio_devices()
    for kind, is_kind in (("inputs", 2), ("outputs", 3)):
        uids = {}
        for c in core:
            if c[is_kind]:
                uids.setdefault(c[0], []).append(c[1])
        for d in devs[kind]:
            if uids.get(d["name"]):
                res[kind, d["index"]] = uids[d["name"]].pop(0)
    return res


def _remember_devices(keys):
    """Cihaz numaraları kulaklık takılıp çıkınca kayar; seçimi kalıcı kılan kimliği ve adıdır."""
    devs = enumerate_devices()
    uids = _device_uids(devs)
    for key in keys:
        kind, idx = DEVICE_KINDS[key], config.get(key)
        config.setdefault("device_names", {})[key] = next((d["name"] for d in devs[kind] if d["index"] == idx), "")
        config.setdefault("device_uids", {})[key] = uids.get((kind, idx), "")


def _restore_devices(devs):
    """Kayıtlı kimliği (yoksa adı) bugünkü numaraya çevirir. Cihaz takılı değilse -1 yazar ama seçimi unutmaz."""
    names = config.setdefault("device_names", {})
    saved = config.setdefault("device_uids", {})
    uids = _device_uids(devs)
    found = []
    for key, kind in DEVICE_KINDS.items():
        if names.get(key):
            same = ([d["index"] for d in devs[kind] if saved.get(key) and uids.get((kind, d["index"])) == saved[key]]
                    or [d["index"] for d in devs[kind] if d["name"] == names[key]])
            if config.get(key) not in same:
                config[key] = same[0] if same else -1
            if not same:
                continue
        found.append(key)
    _remember_devices(found)  # kimliksiz eski config'i tamamlar, değişen adı günceller


def auto_setup_devices(force=False):
    """Mevcut işletim sistemindeki en iyi Kulaklık, Mikrofon ve Sanal Kablo cihazlarını otomatik seçer."""
    if PLATFORM_NAME == "linux":
        ensure_linux_virtual_sink()

    devs = enumerate_devices()
    inputs = devs["inputs"]
    outputs = devs["outputs"]
    in_ids = {d["index"] for d in inputs}
    out_ids = {d["index"] for d in outputs}
    if not force:
        _restore_devices(devs)

    cur_out = int(config.get("out_device", -1))
    cur_mic = int(config.get("mic_device", -1))

    needs_setup = force or (cur_out not in out_ids) or (cur_mic not in in_ids)
    if not needs_setup:
        save_config()
        return {"changed": False, "virtual_cable": _find_virtual_cable(outputs) is not None}

    try:
        def_in, def_out = sd.default.device
    except Exception:
        def_in, def_out = -1, -1

    # 1) En iyi Kulaklık / Hoparlör (OUT)
    best_out = None
    if def_out in out_ids:
        cand = next((d for d in outputs if d["index"] == def_out), None)
        if cand and not _is_virtual_name(cand["name"]):
            best_out = cand
    if best_out is None:
        # Windows'ta WASAPI veya DirectSound gerçek çıkış tercih et
        for d in outputs:
            if not _is_virtual_name(d["name"]):
                best_out = d
                if PLATFORM_NAME != "windows" or "wasapi" in d.get("hostapi", "").lower():
                    break
    if best_out is None and outputs:
        best_out = outputs[0]

    # 2) En iyi Gerçek Mikrofon (MIC)
    best_mic = None
    if def_in in in_ids:
        cand = next((d for d in inputs if d["index"] == def_in), None)
        if cand and not _is_virtual_name(cand["name"]):
            best_mic = cand
    if best_mic is None:
        for d in inputs:
            if not _is_virtual_name(d["name"]):
                best_mic = d
                if PLATFORM_NAME != "windows" or "wasapi" in d.get("hostapi", "").lower():
                    break
    if best_mic is None and inputs:
        best_mic = inputs[0]

    # 3) En iyi Sanal Kablo (SEND -> Discord / Roblox / OBS)
    # Zorlanmadıysa yalnız eksik cihaz doldurulur, geçerli seçimlere dokunulmaz
    virt = _find_virtual_cable(outputs)
    if not force and config.get("send_device") in out_ids:
        pass
    elif virt is not None and (best_out is None or virt["index"] != best_out["index"]):
        config["send_device"] = virt["index"]
        config["send_enabled"] = True
    else:
        config["send_device"] = best_out["index"] if best_out else -1
        config["send_enabled"] = False

    if best_out is not None and (force or cur_out not in out_ids):
        config["out_device"] = best_out["index"]
    if best_mic is not None and (force or cur_mic not in in_ids):
        config["mic_device"] = best_mic["index"]

    # Sanal giriş (BH_IN) varsa seç ama çınlama olmaması için varsayılan gain 0 bırak
    virt_in = next((d for d in inputs if _is_virtual_name(d["name"])), None)
    if not force and config.get("bh_device") in in_ids:
        pass
    elif virt_in is not None:
        config["bh_device"] = virt_in["index"]
    elif best_mic is not None:
        config["bh_device"] = best_mic["index"]

    save_config()
    stream_reset_event.set()
    print(
        f"[auto_setup:{PLATFORM_NAME}] OUT={config['out_device']} MIC={config['mic_device']} "
        f"SEND={config['send_device']} (enabled={config['send_enabled']})",
        flush=True,
    )
    return {"changed": True, "virtual_cable": virt is not None}


def list_sound_files():
    os.makedirs(SOUNDS_DIR, exist_ok=True)
    files = []
    for ext in ("*.wav", "*.mp3", "*.ogg", "*.flac", "*.m4a"):
        files.extend(glob.glob(os.path.join(SOUNDS_DIR, ext)))
    return sorted([os.path.basename(p) for p in files])


def get_sound_durations(sound_files):
    sig = []
    for fn in sound_files:
        p = os.path.join(SOUNDS_DIR, fn)
        try:
            sig.append((fn, os.path.getmtime(p)))
        except OSError:
            sig.append((fn, 0))
    sig_tuple = tuple(sig)
    if _durations_cache["sig"] == sig_tuple:
        return _durations_cache["data"]

    durs = {}
    for fn in sound_files:
        p = os.path.join(SOUNDS_DIR, fn)
        dur = 0.0
        if fn in audio_cache:
            dur = round(len(audio_cache[fn]["data"]) / float(SAMPLE_RATE), 2)
        elif sf is not None:
            try:
                info = sf.info(p)
                if info.frames > 0 and info.samplerate > 0:
                    dur = round(float(info.frames) / float(info.samplerate), 2)
            except Exception:
                dur = 0.0
        durs[fn] = dur
    _durations_cache["sig"] = sig_tuple
    _durations_cache["data"] = durs
    return durs


def load_audio(filename):
    fn = os.path.basename(filename or "")
    if not fn:
        return None
    path = os.path.join(SOUNDS_DIR, fn)
    if not os.path.exists(path):
        return None
    mtime = os.path.getmtime(path)
    cached = audio_cache.get(fn)
    if cached and cached["mtime"] == mtime:
        return cached["data"]

    data = None
    if sf is not None:
        try:
            arr, sr = sf.read(path, dtype="float32", always_2d=True)
            if arr.shape[1] == 1:
                arr = np.repeat(arr, 2, axis=1)
            elif arr.shape[1] > 2:
                arr = arr[:, :2]
            if sr != SAMPLE_RATE and len(arr) > 1:
                new_len = max(1, int(round(len(arr) * float(SAMPLE_RATE) / float(sr))))
                xp = np.linspace(0.0, 1.0, len(arr), dtype=np.float32)
                x_new = np.linspace(0.0, 1.0, new_len, dtype=np.float32)
                resampled = np.empty((new_len, 2), dtype=np.float32)
                resampled[:, 0] = np.interp(x_new, xp, arr[:, 0])
                resampled[:, 1] = np.interp(x_new, xp, arr[:, 1])
                arr = resampled
            data = arr.astype(np.float32, copy=False)
        except Exception:
            data = None

    if data is None:
        try:
            cmd = [
                FFMPEG_BIN, "-v", "error", "-i", path,
                "-vn", "-f", "f32le", "-ac", "2", "-ar", str(SAMPLE_RATE), "-"
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20)
            if res.returncode == 0 and res.stdout:
                n_samples = len(res.stdout) // 8
                if n_samples > 0:
                    data = np.frombuffer(res.stdout[: n_samples * 8], dtype=np.float32).reshape(n_samples, 2).copy()
        except Exception:
            data = None

    if data is not None:
        audio_cache[fn] = {"mtime": mtime, "data": data}
    return data


MAX_OVERLAP_CLIPS = 6
MIC_PRESETS = {
    "clean", "studio_reverb", "hamam", "radio", "toaster", "robot", "deep",
    "chipmunk", "demon", "helium", "cave", "megaphone", "alien", "stadium",
    "darth_vader", "ghost", "telephone", "giant", "cyberpunk", "podcast", "autotune",
}
MIC_PRESET_ALIASES = {
    "studio": "studio_reverb",
    "police": "radio",
    "vader": "darth_vader",
    "tpain": "autotune",
    "ototune": "autotune",
    "melodic": "autotune",
}
_MIC_SLIDER_KEYS = (
    "mic_fx_preset", "mic_reverb", "mic_pitch_semi", "mic_drive",
    "mic_robot", "mic_bitcrush", "mic_echo", "mic_chorus", "mic_autotune",
)
_temp_mic_fx_lock = threading.Lock()
_temp_mic_fx_gen = 0
_temp_mic_fx_prev_snapshot = None


def resolve_mic_preset_name(raw_name: str) -> Optional[str]:
    key = str(raw_name or "").strip().lower()
    if key in MIC_PRESET_ALIASES:
        key = MIC_PRESET_ALIASES[key]
    return key if key in MIC_PRESETS else None


def apply_temp_mic_preset(preset_name: str, duration_sec: float = 15.0):
    """Apply a Mic FX preset temporarily (e.g. from SheekBot chat/channel points) and restore exact previous sliders."""
    global _temp_mic_fx_gen, _temp_mic_fx_prev_snapshot
    resolved = resolve_mic_preset_name(preset_name)
    if not resolved:
        return False
    dur = max(0.05, min(300.0, float(duration_sec or 15.0)))
    with _temp_mic_fx_lock:
        if _temp_mic_fx_prev_snapshot is None:
            with state_lock:
                _temp_mic_fx_prev_snapshot = {k: config.get(k) for k in _MIC_SLIDER_KEYS}
        _temp_mic_fx_gen += 1
        my_gen = _temp_mic_fx_gen
    apply_mic_preset(resolved)

    def _revert():
        global _temp_mic_fx_prev_snapshot
        time.sleep(dur)
        with _temp_mic_fx_lock:
            if _temp_mic_fx_gen != my_gen:
                return
            snap = _temp_mic_fx_prev_snapshot
            _temp_mic_fx_prev_snapshot = None
        if snap:
            with state_lock:
                for k, v in snap.items():
                    if v is not None:
                        config[k] = v
            save_config()

    threading.Thread(target=_revert, daemon=True).start()
    return True


_sound_seq = 0
last_pad_played = {"name": "", "label": "", "image": "", "ts": 0.0}


def _pad_image_url_for(name: str) -> str:
    raw = str(config.get("pad_images", {}).get(name, "") or "").strip()
    if not raw:
        return ""
    if raw.startswith(("http://", "https://")):
        return raw
    if os.path.exists(raw):
        from urllib.parse import quote
        return f"/pad_img/{quote(name)}"
    return ""


def trigger_sound(fn, skip_repeat_stop: bool = False):
    global _sound_seq, last_pad_played
    name, target_path = _resolve_sound_path(fn)
    if not name or not target_path:
        return False
    now = time.monotonic()
    if not skip_repeat_stop:
        with audio_lock:
            recent_same = [s for s in active_sounds if s["name"] == name and (now - float(s.get("started_at", 0.0))) <= 3.0]
            if recent_same:
                active_sounds[:] = [s for s in active_sounds if s["name"] != name]
                return False
    data = load_audio(name)
    if data is None or len(data) == 0:
        return False
    with state_lock:
        is_loop = bool(config.get("loops", {}).get(name, False))
        allow_overlap = bool(config.get("overlap", True))
    with audio_lock:
        if not allow_overlap:
            active_sounds[:] = [s for s in active_sounds if s["name"] != name]
        elif len(active_sounds) >= MAX_OVERLAP_CLIPS:
            # Drop oldest active clip to prevent chat flood DoS
            del active_sounds[: len(active_sounds) - MAX_OVERLAP_CLIPS + 1]
        _sound_seq += 1
        active_sounds.append({
            "id": _sound_seq,
            "name": name,
            "buf": data,
            "pos": 0.0,
            "loop": is_loop,
            "started_at": now,
        })
    lbl = str(config.get("labels", {}).get(name, "") or os.path.splitext(name)[0].replace("sheekbot_", ""))
    last_pad_played = {
        "name": name,
        "label": lbl,
        "image": _pad_image_url_for(name),
        "ts": time.time(),
    }
    return True


def _open_stream_safe(factory, label):
    global last_mixer_status
    try:
        st = factory()
        st.start()
        return st
    except Exception as e:
        last_mixer_status = f"{label}: {e}"
        print(f"[{label}] açılamadı: {e}", flush=True)
        return None


def _close_stream_safe(st):
    if st is not None:
        try:
            st.stop()
            st.close()
        except Exception:
            pass


def _get_dev_channels(dev_index, is_input, fallback):
    try:
        info = sd.query_devices(dev_index)
        ch = int(info.get("max_input_channels" if is_input else "max_output_channels", fallback))
        if is_input:
            return 1 if ch == 1 else min(2, max(1, ch))
        return 2 if ch >= 2 else max(1, ch)
    except Exception:
        return fallback


def _format_for_out(mix2, out_ch, limiter=True):
    if limiter:
        m = np.tanh(mix2).astype(np.float32)
    else:
        m = np.clip(mix2, -1.0, 1.0).astype(np.float32)
    if out_ch == 1:
        return np.mean(m, axis=1, keepdims=True)
    if out_ch > 2:
        padded = np.zeros((m.shape[0], out_ch), dtype=np.float32)
        padded[:, :2] = m
        return padded
    return m


def _open_stream_with_sr(is_input: bool, dev_idx: int, ch: int, label: str):
    """44100 Hz dener; Windows WASAPI / Linux PipeWire 48 kHz cihazlarda otomatik default_samplerate'e düşer."""
    if dev_idx < 0:
        return None, SAMPLE_RATE
    candidates = [SAMPLE_RATE]
    try:
        info = sd.query_devices(dev_idx)
        def_sr = int(round(float(info.get("default_samplerate", SAMPLE_RATE))))
        if def_sr > 0 and def_sr not in candidates:
            candidates.append(def_sr)
    except Exception:
        pass
    for fallback_sr in (48000, 44100):
        if fallback_sr not in candidates:
            candidates.append(fallback_sr)

    cls = sd.InputStream if is_input else sd.OutputStream
    last_err = None
    for sr in candidates:
        blk = max(256, int(round(FRAMES * float(sr) / float(SAMPLE_RATE))))
        try:
            st = cls(device=dev_idx, samplerate=sr, channels=ch, dtype="float32", blocksize=blk)
            st.start()
            return st, sr
        except Exception as e:
            last_err = e
    if last_err is not None:
        print(f"[{label}] açılamadı (sr={candidates}): {last_err}", flush=True)
    return None, SAMPLE_RATE


class _DeckReader:
    """Kuyruktan blok çeker; tampon boşalırsa tıkırtısız susar, biriktirip devam eder."""

    def __init__(self, q, health_key):
        self.q = q
        self.key = health_key
        self.session = None
        self.need = DECK_START_BLOCKS
        self.buffering = True

    def next_block(self, session, ended):
        if session != self.session:
            self.session, self.need, self.buffering = session, DECK_START_BLOCKS, True
        fade_in = False
        if self.buffering:
            if self.q.empty() or (self.q.qsize() < self.need and not ended):
                return None
            self.buffering = False
            fade_in = True
        try:
            blk = self.q.get_nowait()
        except queue.Empty:
            self.buffering = True
            return None
        if fade_in:
            blk = blk * np.linspace(0.0, 1.0, len(blk), dtype="float32")[:, None]
        if not ended and self.q.empty():
            blk = blk * np.linspace(1.0, 0.0, len(blk), dtype="float32")[:, None]
            self.buffering, self.need = True, DECK_REBUFFER_BLOCKS
            audio_health[self.key] += 1
        return blk


class _ClockBridge:
    """İki ses kartının saatini ayıran tampon + blok sınırında sürekli örnekleyici.
    Doluluğa göre hızı en fazla ±%0.4 oynatır, böylece saat farkı tıkırtıya dönüşmez.
    Boşalınca hedefini bir blok büyütür: BlackHole gibi cihazlar sesi 90 ms'lik yığınlarla alıp veriyor."""

    GROW_LIMIT = 8 * FRAMES  # ~185 ms; tampon ancak cihaz yığınla çalışırsa bu kadar büyür

    def __init__(self, src_sr, dst_sr, target=0, health_key=""):
        self.base = float(src_sr) / float(dst_sr)
        self.target = float(target)
        self.key = health_key
        self.lock = threading.Lock()
        self.buf = np.zeros((3, 2), dtype="float32")
        self.pos = 1.0
        self.avg = self.target
        self.primed = target <= 0
        self.fade_in = False

    def push(self, x):
        with self.lock:
            self.buf = np.concatenate((self.buf, x))
            if self.target > 0 and len(self.buf) - self.pos > self.target * 4:
                self.buf = self.buf[-int(self.target) - 3:]
                self.pos, self.avg, self.fade_in = 1.0, self.target, True
                audio_health[self.key] += 1

    def _read(self, n, step):
        idx = self.pos + np.arange(n, dtype="float64") * step
        i = idx.astype(np.int64)
        f = (idx - i).astype("float32")[:, None]
        b = self.buf
        a, c, d, e = b[i - 1], b[i], b[i + 1], b[i + 2]  # 4 noktalı Hermite
        out = c + 0.5 * f * (d - a + f * (2.0 * a - 5.0 * c + 4.0 * d - e + f * (3.0 * (c - d) + e - a)))
        self.pos += n * step
        cut = int(self.pos) - 1
        self.buf = b[cut:]
        self.pos -= cut
        return out

    def convert(self, x):
        """Tek saatli kullanım: ne verildiyse hedef örnekleme hızında döndürür."""
        if self.base == 1.0:
            return x
        self.push(x)
        with self.lock:
            n = int(math.floor((len(self.buf) - 3 - self.pos) / self.base)) + 1
            return self._read(n, self.base) if n > 0 else np.zeros((0, 2), dtype="float32")

    def pull(self, n):
        with self.lock:
            fill = len(self.buf) - self.pos
            if not self.primed:
                if fill < self.target:
                    return np.zeros((n, 2), dtype="float32")
                self.primed, self.fade_in, self.avg = True, True, fill
            self.avg += 0.02 * (fill - self.avg)
            trim = max(-0.004, min(0.004, 0.01 * (self.avg - self.target) / self.target))
            step = self.base * (1.0 + trim)
            avail = int(math.floor((len(self.buf) - 3 - self.pos) / step)) + 1
            if avail < n:
                out = np.zeros((n, 2), dtype="float32")
                if avail > 0:
                    out[:avail] = self._read(avail, step) * np.linspace(1.0, 0.0, avail, dtype="float32")[:, None]
                self.primed = False
                self.target = min(self.GROW_LIMIT, self.target + FRAMES)
                audio_health[self.key] += 1
                return out
            out = self._read(n, step)
            if self.fade_in:
                out = out * np.linspace(0.0, 1.0, n, dtype="float32")[:, None]
                self.fade_in = False
            return out


class _InputPump:
    """Mikrofonu kendi thread'inde okur; mikrofon takılınca müzik durmaz."""

    def __init__(self, stream, sr, health_key="mic"):
        self.stream = stream
        self.frames = max(256, int(round(FRAMES * float(sr) / float(SAMPLE_RATE))))
        self.bridge = _ClockBridge(sr, SAMPLE_RATE, self.frames * 2.25, health_key)
        self.dead = False
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._run, daemon=True)
        self._th.start()

    def _run(self):
        try:
            while not self._stop.is_set():
                buf, _ = self.stream.read(self.frames)
                self.bridge.push(np.repeat(buf, 2, axis=1) if buf.shape[1] == 1 else np.array(buf[:, :2]))
        except Exception as e:
            if not self._stop.is_set():
                log_engine(f"Giriş cihazı durdu: {e}")
            self.dead = True

    def close(self):
        self._stop.set()
        self._th.join(timeout=0.5)
        _close_stream_safe(self.stream)


class _OutputPump:
    """Sanal kabloyu (Discord/OBS) kendi thread'inde ve kendi saatinde besler."""

    def __init__(self, stream, sr, channels):
        self.stream = stream
        self.channels = channels
        self.frames = max(256, int(round(FRAMES * float(sr) / float(SAMPLE_RATE))))
        self.bridge = _ClockBridge(SAMPLE_RATE, sr, FRAMES * 2.25, "send")
        self.error = None
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._run, daemon=True)
        self._th.start()

    def _run(self):
        try:
            while not self._stop.is_set():
                blk = self.bridge.pull(self.frames)
                self.stream.write(_format_for_out(blk, self.channels, limiter=bool(config.get("limiter_enabled", True))))
        except Exception as e:
            self.error = e

    def close(self):
        self._stop.set()
        self._th.join(timeout=0.5)
        _close_stream_safe(self.stream)


class _NoiseGate:
    """Kelime ortasında kesmeyen gate: 250 ms bekleme + yumuşak açılıp kapanma."""

    def __init__(self):
        self.gain = 1.0
        self.hold = 0

    def process(self, x, threshold):
        if threshold <= 0.001:
            target = 1.0
        else:
            rms = float(np.sqrt(np.mean(x * x)))
            if rms >= threshold or (self.gain > 0.5 and rms >= threshold * 0.7):
                self.hold = int(0.25 * SAMPLE_RATE / FRAMES) + 1
            else:
                self.hold = max(0, self.hold - 1)
            target = 1.0 if self.hold > 0 else 0.0
        if target == 1.0 and self.gain == 1.0:
            return x
        out = x * np.linspace(self.gain, target, len(x), dtype="float32")[:, None]
        self.gain = target
        return out


def _low_band(x, state, alpha):
    """180 Hz altı bandı (4 örnekte bir hesapla, arayı doğrusal doldur)."""
    pts = np.empty((len(x) // 4 + 1, x.shape[1]), dtype="float32")
    pts[0] = state
    k = alpha * 4.0
    for i in range(1, len(pts)):
        state = state + k * (x[(i - 1) * 4] - state)
        pts[i] = state
    w = np.arange(1, 5, dtype="float32")[None, :, None] / 4.0
    return (pts[:-1, None] * (1.0 - w) + pts[1:, None] * w).reshape(-1, x.shape[1]), state


def mixer_worker():
    global last_mixer_status, current_music_pos, deck_b_pos, _replay_sample_cursor
    auto_setup_devices(force=False)
    _cf_prev = [1.0, 0.0, 1.0, 0.0]
    _lp_a = np.zeros(2, dtype="float32")
    _lp_b = np.zeros(2, dtype="float32")
    _bass_alpha = float(1.0 - math.exp(-2.0 * math.pi * 180.0 / float(SAMPLE_RATE)))
    _bass_gain = [1.0, 1.0]
    deck_a_reader = _DeckReader(music_pcm_queue, "deck_a")
    deck_b_reader = _DeckReader(deck_b_pcm_queue, "deck_b")
    mic_gate = _NoiseGate()
    health_seen = dict(audio_health)
    health_next = time.monotonic() + 10.0
    while not stop_event.is_set():
        stream_reset_event.clear()
        # Açılamayan girişi her blokta yeniden deneme: her deneme bütün sesi dondurur
        input_retry_at = {"mic": 0.0, "bh": 0.0}
        out_idx = int(config.get("out_device", -1))
        send_idx = int(config.get("send_device", -1))
        send_enabled = bool(config.get("send_enabled", True))
        bh_idx = int(config.get("bh_device", -1))
        mic_idx = int(config.get("mic_device", -1))

        out_ch = _get_dev_channels(out_idx, False, 2)
        send_ch = _get_dev_channels(send_idx, False, 2)
        bh_ch = _get_dev_channels(bh_idx, True, 2)
        mic_ch = _get_dev_channels(mic_idx, True, 1)

        out_stream, out_sr = _open_stream_with_sr(False, out_idx, out_ch, f"OUT({out_idx})")
        send_stream, send_sr = (None, SAMPLE_RATE)
        if send_enabled and send_idx >= 0 and send_idx != out_idx:
            send_stream, send_sr = _open_stream_with_sr(False, send_idx, send_ch, f"SEND({send_idx})")

        bh_stream, bh_sr = (None, SAMPLE_RATE)
        mic_stream, mic_sr = (None, SAMPLE_RATE)

        if out_stream is None and send_stream is None:
            last_mixer_status = "Çıkış cihazı yeniden algılanıyor..."
            auto_setup_devices(force=True)
            time.sleep(0.8)
            continue

        # Kulaklık ana saattir; SEND kendi thread'inde akar. Kulaklık yoksa ana saat SEND olur.
        out_bridge = _ClockBridge(SAMPLE_RATE, out_sr)
        send_bridge = _ClockBridge(SAMPLE_RATE, send_sr)
        send_pump = _OutputPump(send_stream, send_sr, send_ch) if (send_stream is not None and out_stream is not None) else None
        first_write = True
        last_mixer_status = f"Aktif • Kulak:{out_idx} ({out_sr//1000}k) | SEND:{send_idx if send_stream else 'Off'}"

        try:
            while not stop_event.is_set() and not stream_reset_event.is_set():
                mic_gain = float(config.get("mic_gain", 0.85))
                bh_gain = float(config.get("bh_gain", 0.0))
                pad_gain = float(config.get("pad_gain", 1.0))
                pad_pitch = max(0.5, min(2.0, float(config.get("pad_pitch", 1.0))))
                music_gain = float(config.get("music_gain", 0.75))
                dc_music_gain = float(config.get("dc_music_gain", 0.75))
                mic_monitor = bool(config.get("mic_monitor", False))
                noise_gate = float(config.get("noise_gate", 0.0))
                limiter_enabled = bool(config.get("limiter_enabled", True))

                need_mic = (
                    mic_gain > 0.01
                    and mic_idx >= 0
                    and (send_stream is not None or mic_monitor or (recording_active and recording_include_mic))
                )
                if need_mic and mic_stream is None and time.monotonic() >= input_retry_at["mic"]:
                    raw_st, mic_sr = _open_stream_with_sr(True, mic_idx, mic_ch, f"MIC({mic_idx})")
                    input_retry_at["mic"] = time.monotonic() + 5.0
                    if raw_st is not None:
                        mic_stream = _InputPump(raw_st, mic_sr)
                elif mic_stream is not None and (not need_mic or mic_stream.dead):
                    mic_stream.close()
                    mic_stream = None

                bh_loop_conflict = (send_stream is not None and send_idx == bh_idx)
                if bh_gain > 0.01 and bh_stream is None and bh_idx >= 0 and not bh_loop_conflict and time.monotonic() >= input_retry_at["bh"]:
                    raw_st, bh_sr = _open_stream_with_sr(True, bh_idx, bh_ch, f"BH({bh_idx})")
                    input_retry_at["bh"] = time.monotonic() + 5.0
                    if raw_st is not None:
                        bh_stream = _InputPump(raw_st, bh_sr, "bh")
                elif bh_stream is not None and (bh_gain <= 0.01 or bh_loop_conflict or bh_stream.dead):
                    bh_stream.close()
                    bh_stream = None

                mic_stereo = np.zeros((FRAMES, 2), dtype="float32")
                bh_stereo = np.zeros((FRAMES, 2), dtype="float32")
                pad_stereo = np.zeros((FRAMES, 2), dtype="float32")
                raw_music = np.zeros((FRAMES, 2), dtype="float32")

                if mic_stream is not None and mic_gain > 0.01:
                    m_in = mic_gate.process(mic_stream.bridge.pull(FRAMES), noise_gate)
                    mic_stereo = mic_dsp.process(m_in) * mic_gain

                if bh_stream is not None and bh_gain > 0.01 and not bh_loop_conflict:
                    bh_stereo = bh_stream.bridge.pull(FRAMES) * bh_gain

                if not music_stop_event.is_set() and not music_paused and not deck_hold["A"] and (music_gain > 0 or dc_music_gain > 0):
                    deck_blk = deck_a_reader.next_block(music_session_id, current_music_proc is None)
                    if deck_blk is not None:
                        raw_music = music_dsp.process(deck_blk)
                        current_music_pos += FRAMES / float(SAMPLE_RATE)

                raw_deck_b = np.zeros((FRAMES, 2), dtype="float32")
                deck_b_gain = float(config.get("deck_b_gain", 0.85))
                if not deck_b_stop_event.is_set() and not deck_b_paused and not deck_hold["B"] and deck_b_gain > 0.01 and (music_gain > 0 or dc_music_gain > 0):
                    deck_blk = deck_b_reader.next_block(deck_b_session_id, deck_b_proc is None)
                    if deck_blk is not None:
                        raw_deck_b = deck_b_dsp.process(deck_blk) * deck_b_gain
                        deck_b_pos += FRAMES / float(SAMPLE_RATE)

                cf = max(0.0, min(1.0, float(config.get("crossfader", 0.5))))
                # Gerçek Equal-Power DJ Crossfader + Akıllı Bass-Swap (180 Hz altı iki şarkının bası asla çakışmaz!)
                a_cf = math.cos(cf * math.pi * 0.5)
                b_cf = math.sin(cf * math.pi * 0.5)
                deck_a_ear = bool(config.get("deck_a_ear", True))
                deck_a_send = bool(config.get("deck_a_send", True))
                deck_b_ear = bool(config.get("deck_b_ear", True))
                deck_b_send = bool(config.get("deck_b_send", False))

                deck_b_active = (deck_b_proc is not None or not deck_b_pcm_queue.empty()) and not deck_hold["B"]

                # Ortada (0.05 < cf < 0.95) iki şarkı beraberken gerçek DJ Bass-Swap uygula:
                # cf < 0.5: Deck A tam bas, Deck B bası kısık girer | cf >= 0.5: Deck B tam bas, Deck A bası erir!
                a_low_gain = b_low_gain = 1.0
                if deck_b_active and 0.04 < cf < 0.96:
                    a_low_gain = max(0.0, min(1.0, (0.55 - cf) / 0.25)) if cf > 0.30 else 1.0
                    b_low_gain = max(0.0, min(1.0, (cf - 0.45) / 0.25)) if cf < 0.70 else 1.0
                # Bası ayırıp yalnız onu kıs; kazanç blok boyunca yumuşak değişsin (basamak = tıkırtı)
                if min(a_low_gain, _bass_gain[0]) < 0.99:
                    low_a, _lp_a = _low_band(raw_music, _lp_a, _bass_alpha)
                    raw_music = raw_music + low_a * (np.linspace(_bass_gain[0], a_low_gain, FRAMES, dtype="float32")[:, None] - 1.0)
                if min(b_low_gain, _bass_gain[1]) < 0.99:
                    low_b, _lp_b = _low_band(raw_deck_b, _lp_b, _bass_alpha)
                    raw_deck_b = raw_deck_b + low_b * (np.linspace(_bass_gain[1], b_low_gain, FRAMES, dtype="float32")[:, None] - 1.0)
                _bass_gain[0], _bass_gain[1] = a_low_gain, b_low_gain
                # Kulaklıkta (EAR) Deck B aktifken crossfader her zaman çalışsın (CUE modunda bile geçişi duy!).
                # Discord/Mic (SEND) tarafında Deck B CUE-only (deck_b_send=False) ise Discord'a 0 gitsin, Deck A kesilmesin!
                a_ear_t = (a_cf if deck_b_active else 1.0) if deck_a_ear else 0.0
                b_ear_t = (b_cf if deck_b_active else 0.0) if deck_b_ear else 0.0
                a_send_t = (a_cf if (deck_b_active and deck_b_send) else 1.0) if deck_a_send else 0.0
                b_send_t = b_cf if (deck_b_active and deck_b_send) else 0.0

                # Sample-bazlı yumuşak gain rampası (sıfır tıkırtı / sıfır zipper noise)
                a_ear_r = np.linspace(_cf_prev[0], a_ear_t, FRAMES, dtype="float32")[:, None]
                b_ear_r = np.linspace(_cf_prev[1], b_ear_t, FRAMES, dtype="float32")[:, None]
                a_send_r = np.linspace(_cf_prev[2], a_send_t, FRAMES, dtype="float32")[:, None]
                b_send_r = np.linspace(_cf_prev[3], b_send_t, FRAMES, dtype="float32")[:, None]
                _cf_prev[0], _cf_prev[1], _cf_prev[2], _cf_prev[3] = a_ear_t, b_ear_t, a_send_t, b_send_t

                ear_gain = (music_gain ** 2.4) if music_gain <= 1.0 else music_gain
                dc_gain_taper = (dc_music_gain ** 2.4) if dc_music_gain <= 1.0 else dc_music_gain
                ear_music = (raw_music * a_ear_r + raw_deck_b * b_ear_r) * ear_gain
                dc_music = (raw_music * a_send_r + raw_deck_b * b_send_r) * dc_gain_taper
                raw_music = raw_music * a_ear_r + raw_deck_b * b_ear_r

                with audio_lock:
                    still = []
                    for item in active_sounds:
                        buf = item["buf"]
                        buf_len = len(buf)
                        if buf_len == 0:
                            continue
                        pos = float(item["pos"])
                        is_loop = bool(config.get("loops", {}).get(item["name"], item.get("loop", False)))
                        item["loop"] = is_loop

                        if abs(pad_pitch - 1.0) < 0.005:
                            p_int = int(pos)
                            needed = FRAMES
                            out_chunks = []
                            while needed > 0:
                                avail = buf_len - p_int
                                take = min(needed, avail)
                                if take > 0:
                                    out_chunks.append(buf[p_int : p_int + take])
                                    p_int += take
                                    needed -= take
                                if p_int >= buf_len:
                                    if is_loop:
                                        p_int = 0
                                    else:
                                        break
                            if out_chunks:
                                chunk = np.vstack(out_chunks) * pad_gain
                                if len(chunk) < FRAMES:
                                    chunk = np.vstack((chunk, np.zeros((FRAMES - len(chunk), 2), dtype="float32")))
                                pad_stereo += chunk
                            pos = float(p_int)
                        else:
                            idx_f = pos + np.arange(FRAMES, dtype=np.float32) * pad_pitch
                            if is_loop:
                                idx_f = np.mod(idx_f, float(buf_len))
                                valid_n = FRAMES
                            else:
                                valid_mask = idx_f < (buf_len - 1)
                                valid_n = int(np.sum(valid_mask))
                                idx_f = idx_f[:valid_n]
                            if valid_n > 0:
                                i0 = np.floor(idx_f).astype(np.int32)
                                i1 = np.minimum(i0 + 1, buf_len - 1)
                                frac = (idx_f - i0)[:, None]
                                chunk = (buf[i0] * (1.0 - frac) + buf[i1] * frac) * pad_gain
                                if valid_n < FRAMES:
                                    pad_stereo[:valid_n] += chunk
                                else:
                                    pad_stereo += chunk
                            pos = pos + FRAMES * pad_pitch
                            if is_loop:
                                pos = pos % float(buf_len)

                        if is_loop or pos < buf_len:
                            item["pos"] = pos
                            still.append(item)

                    active_sounds[:] = still

                ear_mix = bh_stereo + pad_stereo + ear_music + (mic_stereo if mic_monitor else 0.0)
                send_mix = mic_stereo + bh_stereo + pad_stereo + dc_music

                levels["music"] = float(np.sqrt(np.mean(raw_music * raw_music)))
                levels["ear"] = float(np.sqrt(np.mean(ear_mix * ear_mix)))
                levels["send"] = float(np.sqrt(np.mean(send_mix * send_mix))) if send_stream is not None else 0.0

                if send_pump is not None:
                    if send_pump.error is not None:
                        raise send_pump.error
                    send_pump.bridge.push(send_mix)
                elif send_stream is not None:
                    send_stream.write(_format_for_out(send_bridge.convert(send_mix), send_ch, limiter=limiter_enabled))
                if out_stream is not None:
                    late = out_stream.write(_format_for_out(out_bridge.convert(ear_mix), out_ch, limiter=limiter_enabled))
                    if late and not first_write:
                        audio_health["out"] += 1
                    first_write = False

                if time.monotonic() >= health_next:
                    health_next = time.monotonic() + 10.0
                    diff = {k: v - health_seen[k] for k, v in audio_health.items() if v != health_seen[k]}
                    if diff:
                        health_seen = dict(audio_health)
                        src = "internet/akış" if set(diff) <= {"deck_a", "deck_b"} else "ses cihazı/CPU"
                        log_engine(f"Ses kesintisi (son 10 sn, {src}): {diff}")

                # Kayıt ve video, kulaklık ses kaydırıcısından bağımsızdır: kısık dinlerken kayıt kısılmasın
                rec_music = raw_music * REC_MUSIC_GAIN
                if recording_active:
                    rec_block = rec_music + pad_stereo + (mic_stereo if recording_include_mic else 0.0)
                    if limiter_enabled:
                        rec_block = np.tanh(rec_block)
                    try:
                        recording_queue.put_nowait(np.clip(rec_block, -1.0, 1.0).astype("float32", copy=True))
                    except queue.Full:
                        pass

                # Always-on 90s live mix replay ring buffer (locked to exact audio sample index!)
                live_mix_blk = rec_music + pad_stereo
                if float(np.max(np.abs(live_mix_blk))) > 1e-4:
                    if limiter_enabled:
                        live_mix_blk = np.tanh(live_mix_blk)
                    blk_c = np.clip(live_mix_blk, -1.0, 1.0).astype("float32", copy=True)
                    with replay_lock:
                        cur_s = _replay_sample_cursor
                        _replay_sample_cursor += FRAMES
                        replay_audio_ring.append((cur_s, blk_c))
                        if len(replay_audio_ring) % 6 == 1:
                            eff_cf = round(float(config.get("crossfader", 0.0)), 3) if deck_b_active else 0.0
                            replay_meta_ring.append({
                                "s": cur_s,
                                "crossfader": eff_cf,
                                "a_title": current_music_title,
                                "a_artist": current_music_artist,
                                "a_art": current_music_art,
                                "b_title": deck_b_title,
                                "b_artist": deck_b_artist,
                                "b_art": deck_b_art,
                            })
        except Exception as e:
            last_mixer_status = f"Akış yenileniyor: {e}"
            print("Mixer hatası:", e, flush=True)
            time.sleep(0.4)
        finally:
            if send_pump is not None:
                send_pump.close()
            else:
                _close_stream_safe(send_stream)
            for pump in (mic_stream, bh_stream):
                if pump is not None:
                    pump.close()
            _close_stream_safe(out_stream)


RECORDINGS_DIR = os.path.join(os.path.expanduser("~"), "Music", "SoundpadStudio_Mixes")
REC_MUSIC_GAIN = 0.75 ** 2.4  # kaydırıcının varsayılanı (%75)
recording_lock = threading.Lock()
recording_active = False
recording_format = "wav"
recording_include_mic = False
recording_start_ts = 0.0
recording_status = ""
last_recording_path = ""
recording_queue: "queue.Queue[Optional[np.ndarray]]" = queue.Queue(maxsize=400)
recording_thread: Optional[threading.Thread] = None
recording_keyframes: list[dict] = []
REPLAY_MAX_BLOCKS = int(120.0 * SAMPLE_RATE / FRAMES)
replay_lock = threading.Lock()
_replay_sample_cursor = 0
replay_audio_ring: deque = deque(maxlen=REPLAY_MAX_BLOCKS)
replay_meta_ring: deque = deque(maxlen=800)
video_export_active = False
video_export_progress = 0.0
video_export_status = ""
last_video_path = ""
video_export_lock = threading.Lock()


def _recording_timeline_sampler():
    """Capture Deck A/B + crossfader keyframes every 0.25s while recording_active."""
    last_sig = None
    while recording_active and not stop_event.is_set():
        t = round(max(0.0, time.time() - recording_start_ts), 3)
        b_live = (deck_b_proc is not None or not deck_b_pcm_queue.empty()) and (not deck_b_paused) and not deck_hold["B"] and bool(deck_b_title)
        cf = round(float(config.get("crossfader", 0.0)), 3) if b_live else 0.0
        sig = (cf, current_music_title, deck_b_title)
        if last_sig is None or sig != last_sig or (len(recording_keyframes) == 0):
            recording_keyframes.append({
                "t": t,
                "crossfader": cf,
                "a_title": current_music_title,
                "a_artist": current_music_artist,
                "a_art": current_music_art,
                "b_title": deck_b_title,
                "b_artist": deck_b_artist,
                "b_art": deck_b_art,
            })
            last_sig = sig
        time.sleep(0.25)


def _mix_sidecar_path(audio_path: str) -> str:
    """Geçiş zamanları gizli klasörde durur: kayıt klasöründe yalnızca ses ve video görünsün."""
    folder = os.path.join(RECORDINGS_DIR, ".mixmeta")
    os.makedirs(folder, exist_ok=True)
    if os.name == "nt":
        ctypes.windll.kernel32.SetFileAttributesW(folder, 2)  # FILE_ATTRIBUTE_HIDDEN
    return os.path.join(folder, os.path.splitext(os.path.basename(audio_path))[0] + ".mixmeta.json")


def _tidy_recordings():
    """Eski sürümlerin kayıtların yanına bıraktığı yardımcı dosyaları gizli klasöre taşı."""
    if not os.path.isdir(RECORDINGS_DIR):
        return
    try:
        for fn in os.listdir(RECORDINGS_DIR):
            if fn.endswith((".mixmeta.json", ".caption.txt")):
                os.replace(os.path.join(RECORDINGS_DIR, fn), os.path.join(os.path.dirname(_mix_sidecar_path(fn)), fn))
    except OSError as e:
        log_engine(f"Kayıt klasörü toplanamadı: {e}")


def _save_mix_sidecar(audio_path: str):
    """Write the deck timeline of a recorded mix for animated video export."""
    try:
        sidecar = _mix_sidecar_path(audio_path)
        payload = {
            "version": APP_VERSION,
            "deck_a": {
                "title": current_music_title,
                "artist": current_music_artist,
                "art": current_music_art,
            },
            "deck_b": {
                "title": deck_b_title,
                "artist": deck_b_artist,
                "art": deck_b_art,
            },
            "keyframes": list(recording_keyframes),
        }
        with open(sidecar, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log_engine(f"Mix sidecar kayıt hatası: {e}")


def _rescue_recording(temp_wav: str, final_path: str) -> str:
    """Yarım kalan MP3'ü at, kaydın kendisi olan WAV'ı görünür adla sakla. Kaydın son yolunu döndürür."""
    wav_path = os.path.splitext(final_path)[0] + ".wav"
    try:
        if final_path != wav_path and os.path.exists(final_path):
            os.remove(final_path)
        os.replace(temp_wav, wav_path)
        return wav_path
    except OSError as e:
        log_engine(f"Kayıt yeniden adlandırılamadı, geçici dosyada duruyor: {temp_wav} ({e})")
        return temp_wav


def _recording_writer_worker(fmt: str, temp_wav: str, final_path: str):
    global recording_status, last_recording_path, recording_start_ts
    got_audio = False
    try:
        os.makedirs(RECORDINGS_DIR, exist_ok=True)
        with sf.SoundFile(temp_wav, mode="w", samplerate=SAMPLE_RATE, channels=2, subtype="PCM_16") as wf:
            while True:
                blk = recording_queue.get()
                if blk is None:
                    break
                if not got_audio:
                    if float(np.max(np.abs(blk))) < 1e-4:
                        continue
                    got_audio = True
                    recording_start_ts = time.time()
                    recording_keyframes.clear()
                wf.write(blk)
        if fmt == "mp3":
            recording_status = "MP3 dönüştürülüyor..."
            ffmpeg_bin = FFMPEG_BIN or resolve_bin("ffmpeg", "ffmpeg")
            res = subprocess.run(
                [ffmpeg_bin, "-y", "-i", temp_wav, "-codec:a", "libmp3lame", "-b:a", "320k", final_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=120,
            )
            if res.returncode == 0 and os.path.exists(final_path):
                try:
                    os.remove(temp_wav)
                except OSError:
                    pass
                last_recording_path = final_path
                recording_status = f"Kaydedildi: {os.path.basename(final_path)}"
            else:
                last_recording_path = _rescue_recording(temp_wav, final_path)
                recording_status = f"FFmpeg MP3 hatası — WAV kaydedildi: {os.path.basename(last_recording_path)}"
        else:
            os.replace(temp_wav, final_path)
            last_recording_path = final_path
            recording_status = f"Kaydedildi: {os.path.basename(final_path)}"
        log_engine(f"Mix kaydedildi: {last_recording_path}")
        if last_recording_path:
            _save_mix_sidecar(last_recording_path)
    except Exception as e:
        recording_status = f"Kayıt hatası: {e}"
        log_engine(f"Mix kayıt hatası: {e}")
        if not os.path.exists(temp_wav):
            return
        if got_audio:
            last_recording_path = _rescue_recording(temp_wav, final_path)
            recording_status = f"Kayıt hatası, WAV saklandı: {os.path.basename(last_recording_path)} ({e})"
            _save_mix_sidecar(last_recording_path)
        else:
            try:
                os.remove(temp_wav)
            except OSError as rm_err:
                log_engine(f"Boş geçici kayıt silinemedi: {rm_err}")


def start_mix_recording(fmt: str = "wav", include_mic: bool = False):
    global recording_active, recording_format, recording_include_mic, recording_start_ts, recording_status, recording_thread
    fmt = str(fmt or "wav").strip().lower()
    if fmt not in ("wav", "mp3"):
        fmt = "wav"
    with recording_lock:
        if recording_active:
            return
        os.makedirs(RECORDINGS_DIR, exist_ok=True)
        while not recording_queue.empty():
            try:
                recording_queue.get_nowait()
            except queue.Empty:
                break
        stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        temp_wav = os.path.join(RECORDINGS_DIR, f".tmp_mix_{stamp}.wav")
        final_path = os.path.join(RECORDINGS_DIR, f"mix_{stamp}.{fmt}")
        recording_format = fmt
        recording_include_mic = bool(include_mic)
        recording_start_ts = time.time()
        recording_keyframes.clear()
        recording_status = f"Kaydediliyor ({fmt.upper()})..."
        recording_active = True
        threading.Thread(target=_recording_timeline_sampler, daemon=True).start()
        recording_thread = threading.Thread(
            target=_recording_writer_worker,
            args=(fmt, temp_wav, final_path),
            daemon=True,
        )
        recording_thread.start()
        log_engine(f"Mix kaydı başladı ({fmt.upper()}, mic={recording_include_mic})")


def stop_mix_recording():
    global recording_active, recording_thread
    with recording_lock:
        if not recording_active:
            return
        recording_active = False
        try:
            recording_queue.put(None, timeout=1.0)
        except queue.Full:
            pass
        t = recording_thread
        recording_thread = None
    if t is not None and t.is_alive():
        t.join(timeout=8.0)


def _find_latest_mix_audio() -> str:
    candidates = []
    if last_recording_path and os.path.exists(last_recording_path):
        candidates.append((os.path.getmtime(last_recording_path), last_recording_path))
    if os.path.isdir(RECORDINGS_DIR):
        for fn in os.listdir(RECORDINGS_DIR):
            if fn.startswith(".") or fn.startswith("live_mix_"):
                continue
            if fn.lower().endswith((".mp3", ".wav")):
                full = os.path.join(RECORDINGS_DIR, fn)
                candidates.append((os.path.getmtime(full), full))
    candidates.sort(reverse=True)
    return candidates[0][1] if candidates else ""


def _dump_replay_buffer_mix() -> str:
    """Save the last ~90s of live mixed audio + exact sample-locked keyframes to a fresh WAV + timeline file."""
    if sf is None:
        return ""
    with replay_lock:
        if len(replay_audio_ring) < int(1.5 * SAMPLE_RATE / FRAMES):
            return ""
        aud_items = list(replay_audio_ring)
        meta_items = list(replay_meta_ring)
    s0 = aud_items[0][0]
    s_end = aud_items[-1][0] + FRAMES
    os.makedirs(RECORDINGS_DIR, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
    wav_path = os.path.join(RECORDINGS_DIR, f"live_mix_{stamp}.wav")
    sidecar = _mix_sidecar_path(wav_path)
    with sf.SoundFile(wav_path, mode="w", samplerate=SAMPLE_RATE, channels=2, subtype="PCM_16") as wf:
        for _, blk in aud_items:
            wf.write(blk)
    keyframes = []
    for m in meta_items:
        ms = m["s"]
        if s0 - FRAMES <= ms <= s_end:
            keyframes.append({
                "t": round(max(0.0, (ms - s0) / float(SAMPLE_RATE)), 3),
                "crossfader": m["crossfader"],
                "a_title": m["a_title"],
                "a_artist": m["a_artist"],
                "a_art": m["a_art"],
                "b_title": m["b_title"],
                "b_artist": m["b_artist"],
                "b_art": m["b_art"],
            })
    first_k = keyframes[0] if keyframes else {}
    last_k = keyframes[-1] if keyframes else {}
    payload = {
        "version": APP_VERSION,
        "deck_a": {
            "title": first_k.get("a_title") or current_music_title,
            "artist": first_k.get("a_artist") or current_music_artist,
            "art": first_k.get("a_art") or current_music_art,
        },
        "deck_b": {
            "title": last_k.get("b_title") or deck_b_title,
            "artist": last_k.get("b_artist") or deck_b_artist,
            "art": last_k.get("b_art") or deck_b_art,
        },
        "keyframes": keyframes,
    }
    with open(sidecar, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return wav_path


def _set_export_progress(pct: float, msg: str):
    global video_export_progress, video_export_status
    video_export_progress = round(max(0.0, min(1.0, float(pct))), 3)
    video_export_status = msg


def _render_video(audio_path: str, output_path: str, meta: dict, aspect: str) -> str:
    """Videoyu düşük öncelikli ayrı süreçte çizer: canlı mikserle aynı Python kilidini paylaşmasın."""
    proc = subprocess.Popen(
        [sys.executable, os.path.join(BASE_DIR, "mix_video_exporter.py"), audio_path, output_path, aspect,
         FFMPEG_BIN or resolve_bin("ffmpeg", "ffmpeg")],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
        creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0),
    )
    tail = ""
    with proc:
        proc.stdin.write(json.dumps(meta))
        proc.stdin.close()
        for line in proc.stdout:
            if stop_event.is_set():
                proc.terminate()
            if line.startswith("@"):
                _set_export_progress(*json.loads(line[1:]))
            else:
                tail = line.strip() or tail
    if proc.returncode != 0:
        raise RuntimeError(tail or f"video süreci kapandı ({proc.returncode})")
    return output_path


def start_mix_video_export(aspect: str = "vertical", audio_path: str = ""):
    """Render an animated DJ mix MP4 video from the latest recorded mix or live replay buffer."""
    global video_export_active, video_export_progress, video_export_status
    with video_export_lock:
        if video_export_active:
            return False
        explicit = str(audio_path or "").strip()
        if explicit:
            target_audio = explicit
        elif last_recording_path and os.path.exists(last_recording_path):
            target_audio = last_recording_path
        else:
            target_audio = _dump_replay_buffer_mix() or _find_latest_mix_audio()
        if target_audio:
            target_audio = os.path.realpath(target_audio)
            rec_real = os.path.realpath(RECORDINGS_DIR)
            if not target_audio.startswith(rec_real + os.sep) or not os.path.exists(target_audio):
                video_export_status = "Geçersiz veya bulunamayan mix dosyası"
                return False
        if not target_audio:
            video_export_status = "Önce 'Mixi Kaydet' ile bir mix kaydetmelisin!"
            return False

        aspect_norm = "landscape" if str(aspect).strip().lower() in ("landscape", "16:9", "wide") else "vertical"
        tag = "16x9" if aspect_norm == "landscape" else "9x16"
        out_path = f"{os.path.splitext(target_audio)[0]}_{tag}.mp4"
        video_export_active = True
        video_export_progress = 0.02
        video_export_status = "Video hazırlanıyor..."

    def _run():
        global video_export_active, video_export_progress, video_export_status, last_video_path
        try:
            try:
                with open(_mix_sidecar_path(target_audio), encoding="utf-8") as f:
                    meta = json.load(f)
            except (OSError, ValueError) as e:
                log_engine(f"Mix zaman çizelgesi okunamadı, çalan parçalar kullanılıyor: {e}")
                meta = {
                    "deck_a": {"title": current_music_title, "artist": current_music_artist, "art": current_music_art},
                    "deck_b": {"title": deck_b_title, "artist": deck_b_artist, "art": deck_b_art},
                    "keyframes": [],
                }

            res_path = _render_video(target_audio, out_path, meta, aspect_norm)
            last_video_path = res_path
            video_export_progress = 1.0
            video_export_status = f"Video hazır: {os.path.basename(res_path)}"
            log_engine(f"Mix videosu oluşturuldu: {res_path}")
        except Exception as e:
            video_export_status = f"Video hatası: {e}"
            log_engine(f"Mix video export hatası: {e}")
        finally:
            video_export_active = False

    threading.Thread(target=_run, daemon=True).start()
    return True


MUSIC_FX_NAMES = {
    "clean": "", "custom": "Custom FX", "slowed_reverb": "Slowed + Reverb", "nightcore": "Nightcore",
    "bass_boost": "Bass Boost", "underwater": "Underwater", "8d_audio": "8D Audio", "lofi_radio": "Lo-Fi Radio",
    "concert": "Concert Hall", "vaporwave": "Vaporwave", "club_outside": "Outside Club", "phaser_trip": "Psychedelic",
    "earrape_bass": "Mega Bass", "telephone_music": "Vintage Phone", "cathedral": "Cathedral",
}


def _run_tool(cmd, timeout):
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if res.returncode != 0:
        raise RuntimeError((res.stderr or "").strip().split("\n")[-1][-200:] or f"{os.path.basename(cmd[0])}: {res.returncode}")


def _download_track(query: str, duration: float, folder: str) -> str:
    """Çalan şarkıyı bütün olarak indirir. YouTube bazen geçici 403 veriyor: önce aynı şarkı yeniden denenir."""
    # shortcut: 30 dk sınırı, daha uzun setler istenirse diskteki geçici WAV'ları parçala
    limit = "!is_live & duration<=?1800"
    url = _sanitize_media_url(query)
    tries = [(url or f"ytsearch1:{query}", limit)] * 3
    if not url and duration > 15.0:
        # SoundCloud araması başka bir şarkı bulabilir: yalnızca süresi tutarsa kabul et
        tries.append((f"scsearch1:{query}", f"{limit} & duration>={duration - 8:.0f} & duration<={duration + 8:.0f}"))
    error = None
    for target, match in tries:
        try:
            _run_tool(
                [YT_DLP_BIN, "-f", "ba[ext=webm]/ba[ext=m4a]/bestaudio/best", "--no-playlist", "--no-warnings", "--quiet",
                 "--match-filter", match, "-o", os.path.join(folder, "src.%(ext)s"), "--", target], 600)
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            error = e
            log_engine(f"Şarkı indirilemedi ({target}): {e}")
            time.sleep(1.0)
            continue
        found = glob.glob(os.path.join(glob.escape(folder), "src.*"))
        if found:
            return found[0]
    raise RuntimeError(error or "şarkı bulunamadı, canlı yayın ya da 30 dakikadan uzun")


def _render_music_fx(src: str, dst: str, cfg: dict):
    """src'yi cfg'deki müzik efektleriyle dst'ye basar. Pitch burada gerçek hızdır: slowed uzar, nightcore kısalır."""
    ffmpeg_bin = FFMPEG_BIN or resolve_bin("ffmpeg", "ffmpeg")
    semi = float(cfg.get("music_pitch_semi", 0.0))
    cfg = {**cfg, "music_pitch_semi": 0.0}
    af = f"aresample={SAMPLE_RATE}"
    if abs(semi) >= 0.15:
        af += f",asetrate={round(SAMPLE_RATE * 2 ** (semi / 12))},aresample={SAMPLE_RATE}"
    if float(cfg.get("music_reverb", 0.0)) > 0.01:
        af += ",apad=pad_dur=4"  # yankının kuyruğu kesilmesin
    dry, wet = dst + ".dry.wav", dst + ".wet.wav"
    _run_tool([ffmpeg_bin, "-y", "-v", "error", "-i", src, "-vn", "-af", af, "-ac", "2", "-c:a", "pcm_f32le", dry], 600)
    os.remove(src)  # uzun şarkıda geçici dosyalar diski doldurmasın
    dsp, peak = LiveMusicDSP(SAMPLE_RATE), 0.0
    with sf.SoundFile(wet, mode="w", samplerate=SAMPLE_RATE, channels=2, subtype="FLOAT") as out:
        for blk in sf.blocks(dry, blocksize=FRAMES * 8, dtype="float32", always_2d=True):
            blk = dsp.process(blk, cfg)
            peak = max(peak, float(np.max(np.abs(blk))))
            out.write(blk)
            time.sleep(0.001)  # canlı mikser sırasını beklemesin
    os.remove(dry)
    if peak < 1e-4:
        raise RuntimeError("şarkıdan ses gelmedi")
    codec = ["-c:a", "libmp3lame", "-b:a", "320k"] if dst.endswith(".mp3") else ["-c:a", "pcm_s16le"]
    _run_tool([ffmpeg_bin, "-y", "-v", "error", "-i", wet, "-af", f"volume={min(1.0, 0.98 / peak):.5f}", *codec, dst], 600)


def start_music_fx_export(fmt: str):
    """Deck A'daki şarkıyı o an açık olan müzik efektleriyle baştan sona dosyaya çevirir (wav, mp3, vertical, landscape)."""
    global video_export_active
    with video_export_lock:
        if video_export_active:
            return False
        query, title, artist, art = current_music_query, current_music_title, current_music_artist, current_music_art
        duration = current_music_duration
        cfg = {k: v for k, v in config.items() if k.startswith("music_")}
        if not query:
            _set_export_progress(0.0, "Dışa aktarmak için önce bir şarkı çal")
            return False
        video_export_active = True
        _set_export_progress(0.02, "Şarkı indiriliyor...")

    def _run():
        global video_export_active, last_video_path
        try:
            fx = MUSIC_FX_NAMES.get(str(cfg.get("music_fx_preset")), "Custom FX")
            full_title = f"{title} ({fx})" if fx else title
            meta = {"deck_a": {"title": full_title, "artist": artist, "art": art}, "deck_b": {}, "keyframes": [], "hook_text": fx or title}
            is_video = fmt in ("vertical", "landscape")
            ext = {"vertical": "_9x16.mp4", "landscape": "_16x9.mp4"}.get(fmt, f".{fmt}")
            # Kısaltma: dosya adı Linux'ta 255 baytı aşamaz
            name = _sanitize_filename(re.sub(r"[/\\]|\.\.", " ", title)[:45]) or "Soundpad"
            name += (f" ({fx})" if fx else "") + time.strftime("_%Y-%m-%d_%H-%M-%S") + ext
            os.makedirs(RECORDINGS_DIR, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="soundpad_fx_") as tmp:
                src = _download_track(query, duration, tmp)
                _set_export_progress(0.1, "Efektler uygulanıyor...")
                done = os.path.join(tmp, "out.mp3" if fmt == "mp3" else "out.wav")
                _render_music_fx(src, done, cfg)
                if is_video:
                    done = _render_video(done, os.path.join(tmp, "out.mp4"), meta, fmt)
                final = os.path.join(RECORDINGS_DIR, name)
                shutil.move(done, final)
            if not is_video:
                # 'Video Al' bu dosyayı seçerse doğru ad ve kapakla çıksın
                with open(_mix_sidecar_path(final), "w", encoding="utf-8") as f:
                    json.dump(meta, f, ensure_ascii=False)
            last_video_path = final
            _set_export_progress(1.0, f"Kaydedildi: {name}")
            log_engine(f"Efektli şarkı dışa aktarıldı: {final}")
        except Exception as e:
            _set_export_progress(0.0, f"Dışa aktarma hatası: {e}")
            log_engine(f"Efektli dışa aktarma hatası: {e}")
        finally:
            video_export_active = False

    threading.Thread(target=_run, daemon=True).start()
    return True


def open_last_video_file():
    target = last_video_path if (last_video_path and os.path.exists(last_video_path)) else RECORDINGS_DIR
    if not os.path.exists(target):
        return
    try:
        if PLATFORM_NAME == "macos":
            subprocess.Popen(["open", target])
        elif PLATFORM_NAME == "windows":
            os.startfile(target)
        else:
            subprocess.Popen(["xdg-open", target])
    except Exception as e:
        log_engine(f"Video açılamadı: {e}")


def open_bug_log_file():
    """Write a clean, secret-free diagnostic bug_report.txt and open it in the OS default text viewer."""
    report_path = os.path.join(tempfile.gettempdir(), "soundpad_studio_bug_report.txt")
    lines = [
        "Soundpad Studio Diagnostic Bug Report",
        "=====================================",
        f"Version:   v{APP_VERSION}",
        f"Platform:  {PLATFORM_NAME} ({sys.platform})",
        f"Python:    {sys.version.split()[0]}",
        f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"Mixer:     {last_mixer_status}",
        f"Audio Dev: out={config.get('out_device')} send={config.get('send_device')} mic={config.get('mic_device')} send_enabled={config.get('send_enabled')}",
        f"Dropouts:  {audio_health} (deck_* = internet, diğerleri = ses cihazı/CPU)",
        "",
        "--- Recent Engine Logs (last 120 lines) ---",
        _get_engine_logs(120) or "(no engine logs recorded yet)",
        "",
    ]
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        if sys.platform == "darwin":
            subprocess.Popen(["open", report_path])
        elif os.name == "nt":
            subprocess.Popen(["notepad", report_path])
        else:
            subprocess.Popen(["xdg-open", report_path])
        return report_path
    except Exception as e:
        log_engine(f"Bug log açılamadı: {e}")
        return ""


def open_recordings_folder():
    os.makedirs(RECORDINGS_DIR, exist_ok=True)
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", RECORDINGS_DIR])
        elif os.name == "nt":
            subprocess.Popen(["explorer", RECORDINGS_DIR])
        else:
            subprocess.Popen(["xdg-open", RECORDINGS_DIR])
    except Exception as e:
        log_engine(f"Klasör açılamadı: {e}")


automix_lock = threading.Lock()
automix_active = False
automix_tracks = []
automix_index = 0
automix_lead = "A"
automix_status = ""
automix_force_next = threading.Event()
automix_stop_event = threading.Event()


def _play_track_on_deck(deck: str, tr: dict, hold: bool = False):
    title = tr.get("title") or "Bilinmeyen Şarkı"
    artist = tr.get("artist") or ""
    art = tr.get("art") or ""
    dur = float(tr.get("duration") or 0.0)
    direct_url = tr.get("url") or ""
    q = f"{artist} - {title}".strip(" -")
    if deck == "A":
        start_music_stream(
            "" if direct_url else q,
            title=title,
            artist=artist,
            art=art,
            duration=dur,
            direct_url=direct_url,
            track_key=tr.get("id") or tr.get("uri") or "",
            hold=hold,
        )
    else:
        start_deck_b_stream(
            "" if direct_url else q,
            title=title,
            artist=artist,
            art=art,
            duration=dur,
            direct_url=direct_url,
            hold=hold,
        )


def _estimate_bpm_from_queue(q: "queue.Queue") -> float:
    """Fast lightweight NumPy autocorrelation BPM estimator (70..170 BPM)."""
    try:
        with q.mutex:
            blocks = list(q.queue)[:140]
        if len(blocks) < 24:
            return 120.0
        env = np.array([float(np.sqrt(np.mean(b * b))) for b in blocks], dtype="float32")
        env = np.maximum(0.0, np.diff(env))
        env = env - float(np.mean(env))
        if float(np.max(np.abs(env))) < 1e-5:
            return 120.0
        env_sr = float(SAMPLE_RATE) / float(FRAMES)  # ~43.066 Hz
        min_lag = max(1, int(round(env_sr * 60.0 / 170.0)))
        max_lag = min(len(env) - 2, int(round(env_sr * 60.0 / 70.0)))
        if max_lag <= min_lag:
            return 120.0
        corr = np.correlate(env, env, mode="full")[len(env) - 1:]
        best_lag = int(min_lag + np.argmax(corr[min_lag:max_lag + 1]))
        bpm = float(env_sr * 60.0 / float(best_lag))
        return round(max(70.0, min(170.0, bpm)), 1)
    except Exception:
        return 120.0


def _compute_beatmatch_semitones(bpm_out: float, bpm_in: float) -> float:
    if bpm_out <= 0 or bpm_in <= 0:
        return 0.0
    ratio = bpm_out / bpm_in
    if ratio > 1.45:
        ratio *= 0.5
    elif ratio < 0.68:
        ratio *= 2.0
    semi = 12.0 * math.log2(max(0.5, min(2.0, ratio)))
    return round(max(-3.5, min(3.5, semi)), 2)


def _wait_for_deck_buffer(q: "queue.Queue", min_blocks: int = 6, timeout_sec: float = 4.5):
    deadline = time.time() + timeout_sec
    while time.time() < deadline and not stop_event.is_set():
        if q.qsize() >= min_blocks:
            return True
        time.sleep(0.08)
    return False


def _smooth_crossfade(
    start_val: float,
    end_val: float,
    duration_sec: float = 7.0,
    cancel_check=None,
) -> bool:
    """25 Hz S-curve smooth crossfade — never mutates Pedalboard PitchShift mid-fade (zero clicks)."""
    step_dt = 0.04
    steps = max(15, int(round(duration_sec / step_dt)))
    for i in range(1, steps + 1):
        if stop_event.is_set():
            return False
        if cancel_check is not None and cancel_check():
            return False
        t = i / float(steps)
        # Smoothstep S-curve for musical DJ transition
        s = t * t * (3.0 - 2.0 * t)
        val = round(start_val + (end_val - start_val) * s, 4)
        with state_lock:
            config["crossfader"] = max(0.0, min(1.0, val))
        time.sleep(step_dt)
    return True


AUTOMIX_PRELOAD_SEC = 45.0  # yt-dlp iki kaynakta en çok 2x18 sn sürer
AUTOMIX_FADE_AT_SEC = 10.0


def _deck_remaining_sec(deck: str) -> float:
    """Deck'te kalan saniye; akış bittiyse parçanın yazılı süresine değil tampona bakar."""
    if deck_state[deck] in ("done", "failed"):
        q = music_pcm_queue if deck == "A" else deck_b_pcm_queue
        return q.qsize() * FRAMES / float(SAMPLE_RATE)
    dur, pos = (current_music_duration, current_music_pos) if deck == "A" else (deck_b_duration, deck_b_pos)
    return dur - pos if dur > 15.0 else 999.0


def _automix_worker(stop_ev):
    global automix_active, automix_index, automix_lead, automix_status, music_paused, deck_b_paused
    loaded = False  # sıradaki parça öbür deck'te bekletiliyor mu
    fails = 0       # üst üste açılamayan parça
    try:
        while not stop_ev.is_set() and not stop_event.is_set():
            lead = automix_lead
            next_deck = "B" if lead == "A" else "A"
            next_q = deck_b_pcm_queue if next_deck == "B" else music_pcm_queue
            next_idx = (automix_index + 1 + fails) % len(automix_tracks)
            next_tr = automix_tracks[next_idx]
            force = automix_force_next.is_set()
            remaining = _deck_remaining_sec(lead)
            lead_paused = music_paused if lead == "A" else deck_b_paused

            if not loaded:
                if force or remaining <= AUTOMIX_PRELOAD_SEC:
                    # Deck'lere yalnız kilit altında ve durdurulmadıysak dokun: stop ile yarışmasın
                    with automix_lock:
                        if stop_ev.is_set():
                            break
                        automix_status = f"Auto-DJ Hazırlanıyor: Deck {next_deck} ({next_tr.get('title', '')[:24]})"
                        _play_track_on_deck(next_deck, next_tr, hold=True)
                    loaded = True
                    continue
            elif deck_state[next_deck] == "failed":
                fails += 1
                loaded = False
                log_engine(f"Auto-Mix: açılamadı, atlanıyor: {next_tr.get('title', '')}")
                if fails >= len(automix_tracks):
                    with automix_lock:
                        if not stop_ev.is_set():
                            automix_status = "Auto-Mix durdu: listedeki hiçbir şarkı açılamadı."
                            log_engine(automix_status)
                    break
                continue
            elif (next_q.qsize() >= DECK_REBUFFER_BLOCKS or deck_state[next_deck] == "done") and (
                force or (not lead_paused and remaining <= AUTOMIX_FADE_AT_SEC)
            ):
                bpm_in = _estimate_bpm_from_queue(next_q)
                with automix_lock:
                    if stop_ev.is_set():
                        break
                    automix_force_next.clear()
                    automix_status = f"Auto-DJ Yumuşak Geçiş: Deck {lead} → Deck {next_deck} ({int(bpm_in)} BPM)"
                    log_engine(automix_status)
                    if next_deck == "A":
                        music_paused = False
                    else:
                        deck_b_paused = False
                    deck_hold[next_deck] = False
                _smooth_crossfade(
                    0.0 if lead == "A" else 1.0,
                    1.0 if lead == "A" else 0.0,
                    duration_sec=min(7.0, max(0.6, remaining)),
                    cancel_check=stop_ev.is_set,
                )
                with automix_lock:
                    if stop_ev.is_set():
                        break
                    if lead == "A":
                        stop_music_stream(clear_track_id=False)
                    else:
                        stop_deck_b_stream(clear_info=False)
                    automix_lead = next_deck
                    automix_index = next_idx
                    automix_status = f"Auto-DJ (Deck {automix_lead} • {int(bpm_in)} BPM): {next_tr.get('title', '')[:28]}"
                loaded, fails = False, 0
            time.sleep(0.5)
    finally:
        with automix_lock:
            if automix_stop_event is stop_ev:  # yeni bir Auto-Mix başladıysa onunkini kapatma
                automix_active = False


def start_playlist_automix():
    global automix_active, automix_tracks, automix_index, automix_lead, automix_status, automix_stop_event
    items = list(track_list)
    if len(items) < 2:
        automix_status = "Auto-Mix için listede en az 2 şarkı olmalı."
        return False
    cancel_smart_mix()
    stop_playlist_automix()
    if config.get("shuffle_mode", False):
        random.shuffle(items)
    stop_ev = threading.Event()
    with automix_lock:
        automix_stop_event.set()
        automix_stop_event = stop_ev
        automix_tracks = items
        automix_index = 0
        automix_lead = "A"
        automix_force_next.clear()
        automix_active = True
        automix_status = f"Auto-Mix (Deck A): {items[0].get('title', '')[:32]}"
    with state_lock:
        config["deck_a_ear"] = True
        config["deck_a_send"] = True
        config["deck_b_ear"] = True
        config["deck_b_send"] = True
        config["crossfader"] = 0.0
    save_config()
    _play_track_on_deck("A", items[0])
    threading.Thread(target=_automix_worker, args=(stop_ev,), daemon=True).start()
    log_engine(f"Playlist Auto-Mix başladı ({len(items)} şarkı)")
    return True


def stop_playlist_automix(keep_decks=False):
    global automix_active, automix_status
    automix_stop_event.set()
    with automix_lock:
        automix_force_next.clear()
        automix_active = False
        automix_status = ""
        if keep_decks:  # Akıllı Mix yüklü iki parçayı kullanacak
            deck_hold["A"] = deck_hold["B"] = False
            return
        # Henüz duyulmamış ön yüklemeyi de kaldır
        if deck_hold["A"]:
            stop_music_stream(clear_track_id=True)
        if deck_hold["B"]:
            stop_deck_b_stream(clear_info=True)


def _parse_ts_sec(raw) -> Optional[float]:
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        if ":" in s:
            parts = s.split(":")
            if len(parts) == 2:
                return max(0.0, float(parts[0]) * 60.0 + float(parts[1]))
            if len(parts) == 3:
                return max(0.0, float(parts[0]) * 3600.0 + float(parts[1]) * 60.0 + float(parts[2]))
        return max(0.0, float(s))
    except (TypeError, ValueError):
        return None


_smart_mix_gen = 0


def cancel_smart_mix():
    """Cancel any in-flight Smart Mix countdown or crossfade immediately."""
    global _smart_mix_gen
    with state_lock:
        _smart_mix_gen += 1


def start_smart_mix(a_at_raw="", b_from_raw="", fade_sec: float = 6.0):
    """Jump/wait to Deck A timestamp, drop Deck B at exact timestamp with smooth equal-power crossfade."""
    global automix_status, _smart_mix_gen
    if not current_music_title or not deck_b_title:
        automix_status = "Akıllı Mix için hem Deck A hem Deck B'de şarkı olmalı!"
        return False
    a_at = _parse_ts_sec(a_at_raw)
    b_from = _parse_ts_sec(b_from_raw)
    if b_from is None:
        b_from = float(config.get("deck_b_cue", 0.0))
    fade_sec = max(1.0, min(20.0, float(fade_sec or 6.0)))
    stop_playlist_automix(keep_decks=True)  # iki mix aynı deck'leri yönetmesin

    with state_lock:
        _smart_mix_gen += 1
        my_gen = _smart_mix_gen

    def _is_cancelled() -> bool:
        return stop_event.is_set() or _smart_mix_gen != my_gen

    def _run():
        global automix_status
        try:
            # Eski Deck B akışını sustur (meta bilgiyi koru) ki lead-in sırasında arkadan sızmasın
            stop_deck_b_stream(clear_info=False)
            with state_lock:
                config["deck_a_ear"] = True
                config["deck_a_send"] = True
                config["deck_b_ear"] = True
                config["deck_b_send"] = True
                config["crossfader"] = 0.0
            with replay_lock:
                replay_audio_ring.clear()
                replay_meta_ring.clear()
            if a_at is not None:
                # Hedef geçilmişse (a_at - 3s üstü), 10 sn'den uzaktaysa veya duraklatılmışsa
                # her zaman ~8 sn öncesine (lead_in) temizce sar ve GERÇEK playback saatini bekle!
                need_seek = (
                    current_music_pos > max(0.0, a_at - 3.0)
                    or (a_at - current_music_pos) > 10.0
                    or music_paused
                )
                if need_seek:
                    lead_in = max(0.0, a_at - 8.0)
                    automix_status = f"Akıllı Mix: Deck A {int(lead_in//60)}:{int(lead_in%60):02d} → {int(a_at//60)}:{int(a_at%60):02d} hazırlanıyor..."
                    is_dir_a = current_music_query.startswith("http")
                    start_music_stream(
                        "" if is_dir_a else current_music_query,
                        initial_pos_sec=lead_in,
                        title=current_music_title,
                        artist=current_music_artist,
                        art=current_music_art,
                        duration=current_music_duration,
                        direct_url=current_music_query if is_dir_a else "",
                        track_key=current_music_track_id,
                    )
                    _wait_for_deck_buffer(music_pcm_queue, min_blocks=4, timeout_sec=5.0)
                if _is_cancelled():
                    return
                # Gerçek current_music_pos hedef saniyeye 1.5 sn kalana kadar bekle (pre-buffer payı)
                deadline = time.time() + 18.0
                while time.time() < deadline and not _is_cancelled() and current_music_pos < max(0.0, a_at - 1.5):
                    rem = max(0.0, a_at - current_music_pos)
                    automix_status = f"Akıllı Mix: {rem:.1f}s sonra Deck B giriyor..."
                    time.sleep(0.1)
                if _is_cancelled():
                    return

            automix_status = f"Akıllı Mix: Deck B {int(b_from//60)}:{int(b_from%60):02d} giriyor..."
            is_dir_b = deck_b_query.startswith("http")
            start_deck_b_stream(
                "" if is_dir_b else deck_b_query,
                initial_pos_sec=b_from,
                title=deck_b_title,
                artist=deck_b_artist,
                art=deck_b_art,
                duration=deck_b_duration,
                direct_url=deck_b_query if is_dir_b else "",
            )
            _wait_for_deck_buffer(deck_b_pcm_queue, min_blocks=6, timeout_sec=5.0)
            if _is_cancelled():
                return
            bpm_b = _estimate_bpm_from_queue(deck_b_pcm_queue)
            automix_status = f"Akıllı Mix: Yumuşak Geçiş ({int(fade_sec)}s • {int(bpm_b)} BPM)"
            log_engine(automix_status)
            finished = _smooth_crossfade(
                0.0,
                1.0,
                duration_sec=fade_sec,
                cancel_check=_is_cancelled,
            )
            if finished and not _is_cancelled():
                automix_status = f"Akıllı Mix Tamamlandı! (Deck B • {int(bpm_b)} BPM)"
        except Exception as e:
            if not _is_cancelled():
                automix_status = f"Akıllı Mix hatası: {e}"
                log_engine(automix_status)

    threading.Thread(target=_run, daemon=True).start()
    return True


def spotify_watcher_worker():
    global music_status_text
    while not stop_event.is_set():
        try:
            if not config.get("live_follow", False):
                time.sleep(1.2)
                continue
            sp = get_spotify_client()
            if sp is None:
                time.sleep(2.5)
                continue
            pb = sp.current_playback()
            if not pb or not pb.get("is_playing") or not pb.get("item"):
                if current_music_track_id:
                    stop_music_stream(clear_track_id=True)
                    music_status_text = "Spotify duraklatıldı"
                time.sleep(1.5)
                continue
            item = pb["item"]
            track_id = item.get("id") or item.get("uri") or item.get("name", "")
            track_name = item.get("name", "")
            artists = ", ".join(a.get("name", "") for a in (item.get("artists") or []) if isinstance(a, dict) and a.get("name"))
            dur = round(float(item.get("duration_ms") or 0.0) / 1000.0, 1)
            imgs = ((item.get("album") or {}).get("images") or [])
            art = imgs[0].get("url", "") if imgs and isinstance(imgs[0], dict) else ""
            progress_sec = float(pb.get("progress_ms") or 0) / 1000.0
            full_label = f"{artists} - {track_name}" if artists else track_name
            if track_id and track_id != current_music_track_id and full_label:
                start_music_stream(
                    f"{full_label} audio",
                    track_key=track_id,
                    initial_pos_sec=progress_sec,
                    title=track_name,
                    artist=artists,
                    art=art,
                    duration=dur,
                )
        except Exception as e:
            music_status_text = f"Spotify takip hatası: {e}"
        time.sleep(1.5)


sheekbot_status = "Bağlı değil"
_sheekbot_sse_lock = threading.Lock()
_sheekbot_sse_gen = 0
_sheekbot_sse_stop: Optional[threading.Event] = None
_sheekbot_sse_thread: Optional[threading.Thread] = None
_sheekbot_active_resp = None
_sheekbot_seen_ids: list = []
_sheekbot_last_event_id: str = ""
_sheekbot_last_trigger: str = ""


def _close_sheekbot_resp():
    global _sheekbot_active_resp
    with _sheekbot_sse_lock:
        r = _sheekbot_active_resp
        _sheekbot_active_resp = None
    if r is not None:
        try:
            sock = getattr(getattr(getattr(r, "fp", None), "raw", None), "_sock", None)
            if sock is not None:
                sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        try:
            r.close()
        except Exception:
            pass


def _parse_iso_utc(ts_str: str) -> Optional[float]:
    s = str(ts_str or "").strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.timestamp()
    except Exception:
        return None


def _match_local_sound_allowlist(raw_arg: str) -> Optional[str]:
    """Match raw viewer text strictly against local soundboard filenames or custom labels (allowlist only).

    User-owned clips take priority over imported ``sheekbot_*`` clips, and punctuation/whitespace/dashes
    are normalized on both sides so ``airhorn``, ``air-horn``, and ``Air Horn`` all resolve cleanly.
    """
    q = str(raw_arg or "").strip().lower().lstrip("!")
    if not q or "/" in q or "\\" in q or ".." in q:
        return None

    def _norm(s: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", s.lower())

    q_norm = _norm(q)
    if not q_norm:
        return None

    sounds = list_sound_files()
    labels = config.get("labels", {})
    # User's own clips first, imported sheekbot_* clips second
    ordered = sorted(sounds, key=lambda fn: (1 if fn.lower().startswith("sheekbot_") else 0, fn.lower()))

    # Pass 1: exact match against filename, stem, stripped sheekbot id, or label
    for fn in ordered:
        fn_low = fn.lower()
        stem = os.path.splitext(fn_low)[0]
        sb_id = stem[len("sheekbot_"):] if stem.startswith("sheekbot_") else ""
        lbl = str(labels.get(fn, "")).strip().lower()
        if q == fn_low or q == stem or (sb_id and q == sb_id) or (lbl and q == lbl):
            return fn

    # Pass 2: normalized alphanumeric match (ignoring spaces, -, _, punctuation)
    for fn in ordered:
        stem = os.path.splitext(fn.lower())[0]
        sb_id = stem[len("sheekbot_"):] if stem.startswith("sheekbot_") else ""
        lbl = str(labels.get(fn, "")).strip()
        if q_norm == _norm(stem) or (sb_id and q_norm == _norm(sb_id)) or (lbl and q_norm == _norm(lbl)):
            return fn

    return None


def _handle_sheekbot_trigger(payload: dict) -> bool:
    """Process one SheekBot SSE trigger safely (dedup + stale drop + strict allowlist)."""
    global _sheekbot_last_trigger, sheekbot_status
    if not isinstance(payload, dict):
        return False
    ev_id = str(payload.get("id") or "").strip()
    if ev_id:
        if ev_id in _sheekbot_seen_ids:
            return False
        _sheekbot_seen_ids.append(ev_id)
        if len(_sheekbot_seen_ids) > 200:
            del _sheekbot_seen_ids[:50]

    # Drop triggers older than 8 seconds (prevents reconnect bursts)
    created_ts = _parse_iso_utc(payload.get("createdAt", ""))
    if created_ts is not None:
        age = time.time() - created_ts
        if age > 8.0:
            log_engine(f"SheekBot stale trigger skipped (age={age:.1f}s): {ev_id}")
            return False

    name = str(payload.get("name") or "").strip().lower().lstrip("!")
    args = str(payload.get("args") or "").strip()
    user = str(payload.get("user") or "viewer")[:40]
    platform = str(payload.get("platform") or "sheekbot")[:20]
    is_test = bool(payload.get("test", False))
    tag = "[TEST] " if is_test else ""

    if name in ("fx", "mic_fx", "voice"):
        preset = resolve_mic_preset_name(args)
        if not preset:
            sheekbot_status = f"SSE Canlı • FX eşleşmedi: {args[:24] or '?'}"
            log_engine(f"SheekBot {tag}unmatched fx arg: {args!r}")
            return False
        dur = float(config.get("sheekbot_fx_duration", 15.0))
        ok = apply_temp_mic_preset(preset, duration_sec=dur)
        if ok:
            _sheekbot_last_trigger = f"{tag}fx:{preset} ({user}@{platform})"
            sheekbot_status = f"SSE Canlı • {_sheekbot_last_trigger}"
            log_engine(f"SheekBot trigger fired: {_sheekbot_last_trigger} ({int(dur)}s)")
        return ok

    if name in ("pad", "sound", "clip"):
        matched = _match_local_sound_allowlist(args)
        if not matched:
            sheekbot_status = f"SSE Canlı • Ses eşleşmedi: {args[:24] or '?'}"
            log_engine(f"SheekBot {tag}unmatched pad arg: {args!r}")
            return False
        ok = trigger_sound(matched, skip_repeat_stop=True)
        if ok:
            _sheekbot_last_trigger = f"{tag}pad:{matched} ({user}@{platform})"
            sheekbot_status = f"SSE Canlı • {_sheekbot_last_trigger}"
            log_engine(f"SheekBot trigger fired: {_sheekbot_last_trigger}")
        return ok

    log_engine(f"SheekBot {tag}ignored unknown trigger name={name!r}")
    return False


def _sheekbot_sse_worker(my_gen: int, my_stop: threading.Event):
    global sheekbot_status, _sheekbot_last_event_id, _sheekbot_active_resp

    def _is_stale() -> bool:
        return my_stop.is_set() or stop_event.is_set() or my_gen != _sheekbot_sse_gen

    backoff = 2.0
    while not _is_stale():
        tok = str(config.get("sheekbot_token") or "").strip()
        enabled = bool(config.get("sheekbot_enabled", False))
        if not tok or not enabled:
            return
        base_url = _normalize_sheekbot_base_url(config.get("sheekbot_base_url", "https://sheekbot.com"))
        stream_url = f"{base_url}/api/app/v1/stream"
        headers = {
            "Authorization": f"Bearer {tok}",
            "Accept": "text/event-stream",
            "Cache-Control": "no-cache",
            "User-Agent": f"SoundpadStudio/{APP_VERSION}",
        }
        if _sheekbot_last_event_id:
            headers["Last-Event-ID"] = _sheekbot_last_event_id
        resp = None
        try:
            if not _is_stale():
                sheekbot_status = "SSE bağlanıyor..."
            req = urllib.request.Request(stream_url, headers=headers, method="GET")
            resp = urllib.request.urlopen(req, timeout=65)
            with _sheekbot_sse_lock:
                if _is_stale():
                    try:
                        resp.close()
                    except Exception:
                        pass
                    return
                _sheekbot_active_resp = resp
            backoff = 2.0
            sheekbot_status = "SSE Canlı Bağlı"
            log_engine(f"SheekBot SSE bağlandı: {stream_url}")
            ev_type = "message"
            ev_id = ""
            data_lines = []
            while not _is_stale():
                raw_line = resp.readline()
                if not raw_line or _is_stale():
                    break
                line = raw_line.decode("utf-8", errors="ignore").rstrip("\r\n")
                if not line:
                    # End of SSE frame
                    if data_lines:
                        raw_data = "\n".join(data_lines)
                        if ev_id:
                            _sheekbot_last_event_id = ev_id
                        if ev_type == "replaced":
                            if not _is_stale():
                                sheekbot_status = "Başka bağlantı devraldı (replaced)"
                                log_engine("SheekBot SSE replaced by newer connection — stopping for this session.")
                            return
                        try:
                            parsed = json.loads(raw_data)
                        except Exception:
                            parsed = None
                        if isinstance(parsed, dict):
                            if ev_id and not parsed.get("id"):
                                parsed["id"] = ev_id
                            if parsed.get("type") == "replaced":
                                if not _is_stale():
                                    sheekbot_status = "Başka bağlantı devraldı (replaced)"
                                    log_engine("SheekBot SSE replaced by newer connection — stopping for this session.")
                                return
                            if ev_type in ("trigger", "message") and parsed.get("name"):
                                _handle_sheekbot_trigger(parsed)
                    ev_type = "message"
                    ev_id = ""
                    data_lines = []
                    continue
                if line.startswith(":"):
                    continue
                if line.startswith("event:"):
                    ev_type = line[6:].strip()
                elif line.startswith("id:"):
                    ev_id = line[3:].strip()
                elif line.startswith("data:"):
                    data_lines.append(line[5:].lstrip())
        except urllib.error.HTTPError as he:
            if _is_stale():
                return
            if he.code in (401, 403):
                sheekbot_status = f"Geçersiz veya iptal edilmiş app token ({he.code})"
                log_engine(f"SheekBot SSE auth error {he.code} — stopping.")
                return
            if he.code == 429:
                ra = he.headers.get("Retry-After") if he.headers else None
                try:
                    wait_s = max(2.0, min(60.0, float(ra))) if ra else backoff
                except Exception:
                    wait_s = backoff
                sheekbot_status = f"Rate limit (429) — {int(wait_s)}s bekleniyor"
                my_stop.wait(wait_s)
                backoff = min(30.0, backoff * 2.0)
                continue
            sheekbot_status = f"SSE HTTP {he.code} — yeniden bağlanıyor"
        except Exception as e:
            if _is_stale():
                return
            sheekbot_status = f"SSE yeniden bağlanıyor ({type(e).__name__})"
        finally:
            with _sheekbot_sse_lock:
                if _sheekbot_active_resp is resp:
                    _sheekbot_active_resp = None
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass
        if _is_stale():
            return
        my_stop.wait(backoff)
        backoff = min(30.0, backoff * 2.0)


def restart_sheekbot_sse():
    global _sheekbot_sse_thread, _sheekbot_sse_gen, _sheekbot_sse_stop
    with _sheekbot_sse_lock:
        _sheekbot_sse_gen += 1
        old_stop = _sheekbot_sse_stop
        old_thread = _sheekbot_sse_thread
        _sheekbot_sse_stop = None
        _sheekbot_sse_thread = None
    if old_stop is not None:
        old_stop.set()
    _close_sheekbot_resp()
    if old_thread is not None and old_thread.is_alive():
        old_thread.join(timeout=1.5)
    if config.get("sheekbot_enabled", False) and str(config.get("sheekbot_token") or "").strip():
        new_stop = threading.Event()
        with _sheekbot_sse_lock:
            my_gen = _sheekbot_sse_gen
            _sheekbot_sse_stop = new_stop
            t = threading.Thread(target=_sheekbot_sse_worker, args=(my_gen, new_stop), daemon=True)
            _sheekbot_sse_thread = t
        t.start()


def _normalize_sheekbot_base_url(raw: str) -> str:
    s = str(raw or "").strip().rstrip("/")
    if not s:
        return "https://sheekbot.com"
    parsed = urlparse(s)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return s
    return "https://sheekbot.com"


def _verify_sheekbot_token(token: str) -> str:
    """Verify SheekBot listen-only app token strictly via /api/app/v1/me (never Control Deck /api/deck/v1/me)."""
    global sheekbot_status
    tok = str(token or "").strip()
    if not tok:
        sheekbot_status = "Bağlı değil"
        return sheekbot_status
    base_url = _normalize_sheekbot_base_url(config.get("sheekbot_base_url", "https://sheekbot.com"))
    endpoint = f"{base_url}/api/app/v1/me"
    try:
        req = urllib.request.Request(
            endpoint,
            headers={
                "Authorization": f"Bearer {tok}",
                "User-Agent": f"SoundpadStudio/{APP_VERSION}",
                "Accept": "application/json",
            },
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            try:
                info = json.loads(raw)
                ok = bool(info.get("ok", True))
            except Exception:
                ok = True
            sheekbot_status = "Bağlandı (OK)" if ok else "Doğrulanamadı"
            log_engine(f"SheekBot app token doğrulandı ({endpoint})")
            return sheekbot_status
    except urllib.error.HTTPError as he:
        if he.code in (401, 403):
            sheekbot_status = "Geçersiz veya iptal edilmiş app token (401)"
        elif he.code == 404:
            sheekbot_status = "Endpoint henüz canlı değil (404)"
        elif he.code == 429:
            sheekbot_status = "Rate limit (429) — biraz sonra tekrar dene"
        else:
            sheekbot_status = f"SheekBot HTTP {he.code}"
    except Exception as e:
        sheekbot_status = f"Bağlantı hatası: {e}"
    return sheekbot_status


_sheekbot_import_lock = threading.Lock()
_sheekbot_importing = False


def import_sheekbot_sounds():
    """Download and cache SheekBot built-in sounds (/api/app/v1/sounds) into SOUNDS_DIR."""
    global _sheekbot_importing
    with _sheekbot_import_lock:
        if _sheekbot_importing:
            return
        _sheekbot_importing = True

    def _run():
        global sheekbot_status, _sheekbot_importing
        try:
            tok = str(config.get("sheekbot_token") or "").strip()
            if not tok:
                sheekbot_status = "Önce SheekBot app token gir"
                return
            base_url = _normalize_sheekbot_base_url(config.get("sheekbot_base_url", "https://sheekbot.com"))
            base_host = (urlparse(base_url).hostname or "").lower()
            req = urllib.request.Request(
                f"{base_url}/api/app/v1/sounds",
                headers={
                    "Authorization": f"Bearer {tok}",
                    "User-Agent": f"SoundpadStudio/{APP_VERSION}",
                    "Accept": "application/json",
                },
                method="GET",
            )
            sheekbot_status = "SheekBot ses listesi alınıyor..."
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            items = data.get("sounds", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
            if not items:
                sheekbot_status = "SheekBot ses listesi boş"
                return
            os.makedirs(SOUNDS_DIR, exist_ok=True)
            added = 0
            cached = 0
            total = len(items)
            for idx, item in enumerate(items, 1):
                if stop_event.is_set():
                    break
                if not isinstance(item, dict):
                    continue
                sid = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(item.get("id") or item.get("name") or f"sound_{idx}")).strip("_")
                if not sid:
                    continue
                surl = str(item.get("url") or "").strip()
                parsed = urlparse(surl)
                if parsed.scheme not in ("http", "https") or ((parsed.hostname or "").lower() not in (base_host, "sheekbot.com")):
                    continue
                ext = os.path.splitext(parsed.path)[1].lower()
                if ext not in (".mp3", ".wav", ".ogg", ".m4a"):
                    ext = ".mp3"
                fn = f"sheekbot_{sid}{ext}"
                dest = os.path.join(SOUNDS_DIR, fn)
                lbl = str(item.get("name") or sid).strip()[:60]
                if os.path.exists(dest) and os.path.getsize(dest) > 0:
                    cached += 1
                    with state_lock:
                        config.setdefault("labels", {}).setdefault(fn, lbl)
                    continue
                tmp_p = dest + ".tmp"
                try:
                    dreq = urllib.request.Request(surl, headers={"User-Agent": f"SoundpadStudio/{APP_VERSION}"})
                    with urllib.request.urlopen(dreq, timeout=10) as dr:
                        raw = dr.read(5 * 1024 * 1024 + 1)
                    if len(raw) > 5 * 1024 * 1024 or len(raw) == 0:
                        continue
                    with open(tmp_p, "wb") as f:
                        f.write(raw)
                    os.replace(tmp_p, dest)
                    added += 1
                    with state_lock:
                        config.setdefault("labels", {})[fn] = lbl
                except Exception:
                    if os.path.exists(tmp_p):
                        try:
                            os.remove(tmp_p)
                        except OSError:
                            pass
                if idx % 8 == 0 or idx == total:
                    sheekbot_status = f"SheekBot sesleri indiriliyor ({idx}/{total})..."
            save_config()
            sheekbot_status = f"SheekBot: {added} yeni, {cached} hazır ({total} ses)"
            log_engine(sheekbot_status)
        except urllib.error.HTTPError as he:
            sheekbot_status = f"SheekBot ses indirme HTTP {he.code}"
        except Exception as e:
            sheekbot_status = f"SheekBot ses indirme hatası: {e}"
        finally:
            _sheekbot_importing = False

    threading.Thread(target=_run, daemon=True).start()


def build_state():
    devs = enumerate_devices()
    sounds = list_sound_files()
    durations = get_sound_durations(sounds)
    with audio_lock:
        playing = sorted(list({s["name"] for s in active_sounds}))
        playing_progress = {}
        for s in active_sounds:
            buf_len = len(s.get("buf", []))
            if buf_len > 0:
                prog = min(1.0, max(0.0, float(s.get("pos", 0.0)) / float(buf_len)))
                playing_progress[s["name"]] = round(prog, 3)

    _sp_cid = (os.environ.get("SPOTIFY_CLIENT_ID") or config.get("spotify_client_id") or SPOTIFY_CLIENT_ID or "").strip()
    _sp_sec = (os.environ.get("SPOTIFY_CLIENT_SECRET") or config.get("spotify_client_secret") or SPOTIFY_CLIENT_SECRET or "").strip()
    _sp_red = (os.environ.get("SPOTIFY_REDIRECT_URI") or config.get("spotify_redirect_uri") or SPOTIFY_REDIRECT_URI or "http://127.0.0.1:8888/callback").strip()
    _sb_tok = str(config.get("sheekbot_token") or "").strip()

    return {
        "devices": devs,
        "version": APP_VERSION,
        "update_info": dict(update_info),
        "platform": PLATFORM_NAME,
        "virtual_cable_found": _find_virtual_cable(devs["outputs"]) is not None,
        "spotify_configured": bool(_sp_cid and _sp_sec),
        "spotify_client_id_hint": (_sp_cid[:6] + "...") if len(_sp_cid) >= 6 else "",
        "spotify_redirect_uri": _sp_red,
        "sheekbot_configured": bool(_sb_tok),
        "sheekbot_token_hint": (_sb_tok[:8] + "...") if len(_sb_tok) >= 8 else "",
        "sheekbot_base_url": _normalize_sheekbot_base_url(config.get("sheekbot_base_url", "https://sheekbot.com")),
        "sheekbot_status": sheekbot_status,
        "sheekbot_enabled": bool(config.get("sheekbot_enabled", False)),
        "sheekbot_fx_duration": float(config.get("sheekbot_fx_duration", 15.0)),
        "mic_device": int(config.get("mic_device", 7)),
        "bh_device": int(config.get("bh_device", 6)),
        "out_device": int(config.get("out_device", 1)),
        "send_device": int(config.get("send_device", 5)),
        "send_enabled": bool(config.get("send_enabled", True)),
        "mic_gain": float(config.get("mic_gain", 0.85)),
        "bh_gain": float(config.get("bh_gain", 0.85)),
        "pad_gain": float(config.get("pad_gain", 1.0)),
        "pad_pitch": float(config.get("pad_pitch", 1.0)),
        "music_gain": float(config.get("music_gain", 0.75)),
        "dc_music_gain": float(config.get("dc_music_gain", 0.75)),
        "live_follow": bool(config.get("live_follow", False)),
        "autoplay_next": bool(config.get("autoplay_next", True)),
        "shuffle_mode": bool(config.get("shuffle_mode", False)),
        "noise_gate": float(config.get("noise_gate", 0.0)),
        "limiter_enabled": bool(config.get("limiter_enabled", True)),
        "engine_logs": _get_engine_logs(25),
        "view_mode": view_mode,
        "active_playlist": active_playlist_info if active_playlist_info else None,
        "overlap": bool(config.get("overlap", True)),
        "loops": config.get("loops", {}),
        "hotkeys": config.get("hotkeys", {}),
        "labels": config.get("labels", {}),
        "pad_images": {k: _pad_image_url_for(k) for k in config.get("pad_images", {}) if _pad_image_url_for(k)},
        "last_pad_played": dict(last_pad_played),
        "stop_hotkey": str(config.get("stop_hotkey", "")),
        "mic_fx_preset": str(config.get("mic_fx_preset", "clean")),
        "mic_reverb": float(config.get("mic_reverb", 0.0)),
        "mic_pitch_semi": float(config.get("mic_pitch_semi", 0.0)),
        "mic_drive": float(config.get("mic_drive", 0.0)),
        "mic_robot": float(config.get("mic_robot", 0.0)),
        "mic_bitcrush": float(config.get("mic_bitcrush", 0.0)),
        "mic_echo": float(config.get("mic_echo", 0.0)),
        "mic_chorus": float(config.get("mic_chorus", 0.0)),
        "mic_autotune": float(config.get("mic_autotune", 0.0)),
        "mic_monitor": bool(config.get("mic_monitor", False)),
        "music_fx_preset": str(config.get("music_fx_preset", "clean")),
        "music_pitch_semi": float(config.get("music_pitch_semi", 0.0)),
        "music_reverb": float(config.get("music_reverb", 0.0)),
        "music_bass": float(config.get("music_bass", 0.0)),
        "music_lowpass": float(config.get("music_lowpass", 0.0)),
        "music_8d": float(config.get("music_8d", 0.0)),
        "deck_b_gain": float(config.get("deck_b_gain", 0.85)),
        "deck_b_pitch_semi": float(config.get("deck_b_pitch_semi", 0.0)),
        "deck_b_mode": str(config.get("deck_b_mode", "full")),
        "crossfader": float(config.get("crossfader", 0.5)),
        "deck_a_ear": bool(config.get("deck_a_ear", True)),
        "deck_a_send": bool(config.get("deck_a_send", True)),
        "deck_b_ear": bool(config.get("deck_b_ear", True)),
        "deck_b_send": bool(config.get("deck_b_send", False)),
        "deck_a_cue": float(config.get("deck_a_cue", 0.0)),
        "deck_b_cue": float(config.get("deck_b_cue", 0.0)),
        "deck_b_title": deck_b_title,
        "deck_b_artist": deck_b_artist,
        "deck_b_art": deck_b_art,
        "deck_b_duration": float(deck_b_duration),
        "deck_b_pos": float(deck_b_pos),
        "deck_b_paused": bool(deck_b_paused),
        "deck_b_status": deck_b_status,
        "recording_active": bool(recording_active),
        "recording_seconds": round(max(0.0, time.time() - recording_start_ts), 1) if recording_active else 0.0,
        "recording_format": recording_format,
        "recording_status": recording_status,
        "last_recording_path": last_recording_path,
        "video_export_active": bool(video_export_active),
        "video_export_progress": float(video_export_progress),
        "video_export_status": video_export_status,
        "last_video_path": last_video_path,
        "automix_active": bool(automix_active),
        "automix_status": automix_status,
        "changelog_md": _read_changelog(),
        "has_pedalboard": bool(HAS_PEDALBOARD),
        "sounds": sounds,
        "durations": durations,
        "playing": playing,
        "playing_progress": playing_progress,
        "status": last_mixer_status,
        "audio_health": dict(audio_health),
        "config_backup": config_backup_name,
        "music_status": music_status_text,
        "current_track": current_music_title,
        "current_artist": current_music_artist,
        "current_art": current_music_art,
        "current_duration": float(current_music_duration),
        "current_pos": float(current_music_pos),
        "music_paused": bool(music_paused),
        "active_list_title": active_list_title,
        "search_results": track_list,
        "queue": play_queue,
        "playlists": playlists,
        "levels": {
            "ear": round(float(levels.get("ear", 0.0)), 4),
            "send": round(float(levels.get("send", 0.0)), 4),
            "music": round(float(levels.get("music", 0.0)), 4),
        },
    }


class APIHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload, code=200, extra_headers=None):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for hk, hv in extra_headers.items():
                self.send_header(hk, hv)
        self.end_headers()
        self.wfile.write(raw)

    def _send_error_json(self, code, message):
        self._send_json({"ok": False, "error": message}, code=code)

    def _validate_host_and_origin(self):
        host = (self.headers.get("Host") or "").strip().lower()
        if host:
            # Allow test servers on 127.0.0.1:<port> / localhost:<port>
            host_only = host.split(":")[0]
            if host_only not in ("127.0.0.1", "localhost"):
                return False, "Invalid Host header"
        origin = (self.headers.get("Origin") or "").strip().lower()
        if origin:
            parsed = urlparse(origin)
            if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost"):
                return False, "Forbidden Origin"
        referer = (self.headers.get("Referer") or "").strip().lower()
        if referer:
            parsed = urlparse(referer)
            if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost"):
                return False, "Forbidden Referer"
        return True, None

    def _is_authenticated(self) -> bool:
        tok_hdr = (self.headers.get("X-Studio-Token") or "").strip()
        if tok_hdr and hmac.compare_digest(tok_hdr, API_TOKEN):
            return True
        cookie_hdr = self.headers.get("Cookie") or ""
        if cookie_hdr:
            jar = SimpleCookie()
            try:
                jar.load(cookie_hdr)
                m = jar.get("sp_session")
                if m and m.value and hmac.compare_digest(m.value.strip(), API_TOKEN):
                    return True
            except Exception:
                pass
        return False

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        ok_ho, err_ho = self._validate_host_and_origin()
        if not ok_ho:
            self._send_error_json(403, err_ho)
            return
        req_path = urlparse(self.path).path
        if req_path == "/state":
            self._send_json(build_state())
        elif req_path == "/overlay":
            overlay_path = os.path.join(BASE_DIR, "web", "overlay.html")
            if os.path.exists(overlay_path):
                with open(overlay_path, "rb") as f:
                    raw = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)
            else:
                self._send_error_json(404, "Overlay not found at web/overlay.html")
        elif req_path.startswith("/pad_img/"):
            from urllib.parse import unquote
            fname = os.path.basename(unquote(req_path[len("/pad_img/"):]))
            raw_img = str(config.get("pad_images", {}).get(fname, "") or "").strip()
            ext = os.path.splitext(raw_img)[1].lower()
            mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
            if raw_img and ext in mime_map and os.path.isfile(raw_img):
                with open(raw_img, "rb") as f:
                    data = f.read(10 * 1024 * 1024)
                self.send_response(200)
                self.send_header("Content-Type", mime_map[ext])
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)
            else:
                self._send_error_json(404, "Pad image not found")
        elif req_path in ("/", "/index.html"):
            if os.path.exists(WEB_UI_PATH):
                with open(WEB_UI_PATH, "rb") as f:
                    raw = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Set-Cookie", f"sp_session={API_TOKEN}; HttpOnly; SameSite=Strict; Path=/")
                self.end_headers()
                self.wfile.write(raw)
            else:
                self._send_error_json(404, "Web UI not found at web/index.html")
        else:
            self._send_json({"ok": True})

    def do_POST(self):
        global music_paused, deck_b_paused, view_mode, _spotify_client, music_status_text, sheekbot_status
        ok_ho, err_ho = self._validate_host_and_origin()
        if not ok_ho:
            self._send_error_json(403, err_ho)
            return
        if not self._is_authenticated():
            self._send_error_json(401, "Unauthorized: missing or invalid API token")
            return

        path = urlparse(self.path).path
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._send_error_json(415, "Content-Type must be application/json")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_error_json(400, "Invalid Content-Length")
            return
        max_len = MAX_UPLOAD_BODY if path in ("/upload_sound", "/set_pad_image") else MAX_JSON_BODY
        if length < 0 or length > max_len:
            self._send_error_json(413, f"Request body exceeds limit ({max_len} bytes)")
            return

        if length > 0:
            try:
                raw_body = self.rfile.read(length)
                body = json.loads(raw_body.decode("utf-8"))
            except Exception:
                self._send_error_json(400, "Invalid JSON payload")
                return
            if not isinstance(body, dict):
                self._send_error_json(400, "JSON body must be an object")
                return
        else:
            body = {}

        if path == "/settings":
            updates = {}
            for k, v in body.items():
                ok, coerced, err = validate_setting(k, v)
                if not ok:
                    self._send_error_json(400, err)
                    return
                updates[k] = coerced
            with state_lock:
                config.update(updates)
                if any(k in updates for k in ("mic_reverb", "mic_pitch_semi", "mic_drive", "mic_robot", "mic_bitcrush", "mic_echo", "mic_chorus", "mic_autotune")):
                    config["mic_fx_preset"] = "custom"
                if any(k in updates for k in ("music_pitch_semi", "music_reverb", "music_bass", "music_lowpass", "music_8d")):
                    config["music_fx_preset"] = "custom"
            save_config()
        elif path == "/mic_preset":
            preset = body.get("preset", "clean")
            if not isinstance(preset, str) or len(preset) > 40:
                self._send_error_json(400, "Invalid preset")
                return
            apply_mic_preset(preset)
        elif path == "/music_preset":
            preset = body.get("preset", "clean")
            if not isinstance(preset, str) or len(preset) > 40:
                self._send_error_json(400, "Invalid preset")
                return
            apply_music_preset(preset)
        elif path == "/devices":
            with state_lock:
                for k in ("mic_device", "bh_device", "out_device", "send_device"):
                    if k in body:
                        val = body[k]
                        if isinstance(val, bool) or not isinstance(val, int) or val < -1 or val > 1024:
                            self._send_error_json(400, f"Invalid device index for '{k}'")
                            return
                        config[k] = val
                _remember_devices([k for k in DEVICE_KINDS if k in body])
                if "send_enabled" in body:
                    if not isinstance(body["send_enabled"], bool):
                        self._send_error_json(400, "Invalid boolean for 'send_enabled'")
                        return
                    config["send_enabled"] = body["send_enabled"]
            save_config()
            stream_reset_event.set()
        elif path == "/search":
            q = body.get("query", "")
            if not isinstance(q, str) or len(q) > 250:
                self._send_error_json(400, "Invalid search query")
                return
            search_tracks(q)
        elif path == "/spotify_liked":
            load_spotify_liked()
        elif path == "/spotify_playlists":
            load_spotify_playlists()
        elif path == "/show_playlists":
            view_mode = "playlists"
        elif path == "/spotify_playlist_tracks":
            load_playlist_tracks(str(body.get("id", "")), str(body.get("name", "Playlist")), str(body.get("art", "")))
        elif path == "/sheekbot_config":
            if body.get("clear"):
                with state_lock:
                    config["sheekbot_token"] = ""
                    config["sheekbot_enabled"] = False
                save_config()
                restart_sheekbot_sse()
                _verify_sheekbot_token("")
            else:
                tok = str(body.get("token") or "").strip()
                burl = str(body.get("base_url") or "").strip()
                need_reconnect = False
                with state_lock:
                    if tok and tok != str(config.get("sheekbot_token") or "").strip():
                        config["sheekbot_token"] = tok
                        need_reconnect = True
                    if burl:
                        norm_burl = _normalize_sheekbot_base_url(burl)
                        if norm_burl != str(config.get("sheekbot_base_url") or "").strip():
                            config["sheekbot_base_url"] = norm_burl
                            need_reconnect = True
                    if "enabled" in body:
                        new_en = bool(body.get("enabled"))
                        if new_en != bool(config.get("sheekbot_enabled", False)):
                            config["sheekbot_enabled"] = new_en
                            need_reconnect = True
                    if "fx_duration" in body:
                        try:
                            d = float(body.get("fx_duration", 15.0))
                            if math.isfinite(d):
                                config["sheekbot_fx_duration"] = max(3.0, min(120.0, d))
                        except (TypeError, ValueError):
                            pass
                save_config()
                cur_tok = str(config.get("sheekbot_token") or "").strip()
                worker_dead = (_sheekbot_sse_thread is None or not _sheekbot_sse_thread.is_alive())
                if need_reconnect or (cur_tok and bool(config.get("sheekbot_enabled", False)) and worker_dead):
                    if cur_tok and bool(config.get("sheekbot_enabled", False)):
                        def _verify_and_connect():
                            _verify_sheekbot_token(cur_tok)
                            restart_sheekbot_sse()
                        threading.Thread(target=_verify_and_connect, daemon=True).start()
                    else:
                        restart_sheekbot_sse()
                        if not bool(config.get("sheekbot_enabled", False)):
                            sheekbot_status = "Bağlı değil"
        elif path == "/sheekbot_test":
            cur_tok = str(config.get("sheekbot_token") or "").strip()
            threading.Thread(target=_verify_sheekbot_token, args=(cur_tok,), daemon=True).start()
        elif path == "/set_pad_image":
            fn = os.path.basename(str(body.get("name", "")).strip())
            img_val = str(body.get("image", "")).strip()
            safe_fn, _ = _resolve_sound_path(fn)
            if not safe_fn:
                self._send_error_json(404, "Sound not found")
                return
            if body.get("data_b64"):
                # Tarayıcı dosya yolunu vermez; web arayüzü görselin içeriğini yollar.
                ext = os.path.splitext(str(body.get("filename") or ""))[1].lower()
                try:
                    raw_bytes = base64.b64decode(str(body["data_b64"]), validate=True)
                except ValueError:
                    raw_bytes = b""
                if not _is_image_bytes(raw_bytes, ext) or len(raw_bytes) > 10 * 1024 * 1024:
                    self._send_error_json(400, "Image must be a PNG, JPEG, GIF or WebP file up to 10 MB")
                    return
                os.makedirs(PAD_IMAGES_DIR, exist_ok=True)
                img_val = os.path.join(PAD_IMAGES_DIR, safe_fn + ext)
                with open(img_val, "wb") as f:
                    f.write(raw_bytes)
            if img_val:
                if img_val.startswith(("http://", "https://")):
                    pass
                else:
                    ext = os.path.splitext(img_val)[1].lower()
                    if ext not in (".png", ".jpg", ".jpeg", ".gif", ".webp") or not os.path.isfile(img_val):
                        self._send_error_json(400, "Invalid image path or URL")
                        return
                with state_lock:
                    config.setdefault("pad_images", {})[safe_fn] = img_val
            else:
                with state_lock:
                    config.setdefault("pad_images", {}).pop(safe_fn, None)
            save_config()
        elif path == "/sheekbot_import_sounds":
            import_sheekbot_sounds()
        elif path == "/spotify_config":
            with state_lock:
                if body.get("clear"):
                    config["spotify_client_id"] = ""
                    config["spotify_client_secret"] = ""
                else:
                    cid = str(body.get("client_id") or "").strip()
                    csec = str(body.get("client_secret") or "").strip()
                    redir = str(body.get("redirect_uri") or "").strip()
                    if cid:
                        config["spotify_client_id"] = cid
                    if csec:
                        config["spotify_client_secret"] = csec
                    if redir:
                        parsed_r = urlparse(redir)
                        if parsed_r.scheme not in ("http", "https"):
                            self._send_error_json(400, "Invalid redirect_uri")
                            return
                        config["spotify_redirect_uri"] = redir
            _spotify_client = None
            save_config()
        elif path == "/play_track":
            title = str(body.get("title", ""))[:200]
            artist = str(body.get("artist", ""))[:200]
            art = str(body.get("art", ""))[:500]
            try:
                dur = max(0.0, float(body.get("duration") or 0.0))
                if not math.isfinite(dur):
                    dur = 0.0
            except (TypeError, ValueError):
                dur = 0.0
            url = str(body.get("url", ""))[:500]
            q = f"{artist} - {title} audio".strip(" -")
            start_music_stream(
                q,
                track_key=str(body.get("id") or url or q)[:200],
                initial_pos_sec=0.0,
                title=title,
                artist=artist,
                art=art,
                duration=dur,
                direct_url=url,
            )
        elif path == "/next_track":
            try:
                step = int(body.get("step") or 1)
            except (TypeError, ValueError):
                step = 1
            play_next_in_list(max(-50, min(50, step)))
        elif path == "/queue_add":
            try:
                dur = max(0.0, float(body.get("duration") or 0.0))
                if not math.isfinite(dur):
                    dur = 0.0
            except (TypeError, ValueError):
                dur = 0.0
            tr = {
                "id": str(body.get("id") or body.get("title") or "")[:200],
                "uri": str(body.get("uri") or "")[:200],
                "title": str(body.get("title") or "")[:200],
                "artist": str(body.get("artist") or "")[:200],
                "art": str(body.get("art") or "")[:500],
                "duration": dur,
                "url": str(body.get("url") or "")[:500],
            }
            if tr["title"]:
                with state_lock:
                    if len(play_queue) < 500:
                        if body.get("front"):
                            play_queue.insert(0, tr)
                        else:
                            play_queue.append(tr)
                    music_status_text = f"Sıraya eklendi ({len(play_queue)}): {tr['title']}"
        elif path == "/queue_clear":
            with state_lock:
                play_queue.clear()
        elif path == "/queue_remove":
            try:
                idx = int(body.get("index", -1))
            except (TypeError, ValueError):
                idx = -1
            with state_lock:
                if 0 <= idx < len(play_queue):
                    play_queue.pop(idx)
        elif path == "/toggle_pause":
            # ffmpeg işini bitirmiş olabilir; tamponda hâlâ ~30 sn ses var
            if current_music_proc is not None or not music_pcm_queue.empty():
                if "paused" in body:
                    music_paused = bool(body["paused"])
                else:
                    music_paused = not music_paused
        elif path == "/seek_music":
            try:
                if "delta" in body:
                    d = float(body.get("delta") or 0.0)
                    if not math.isfinite(d):
                        raise ValueError()
                    sec = max(0.0, current_music_pos + d)
                else:
                    s = float(body.get("seconds") or 0.0)
                    if not math.isfinite(s):
                        raise ValueError()
                    sec = max(0.0, s)
            except (TypeError, ValueError):
                self._send_error_json(400, "Invalid seek value")
                return
            if current_music_title:
                is_direct = current_music_query.startswith("http")
                start_music_stream(
                    "" if is_direct else current_music_query,
                    track_key=current_music_track_id,
                    initial_pos_sec=sec,
                    title=current_music_title,
                    artist=current_music_artist,
                    art=current_music_art,
                    duration=current_music_duration,
                    direct_url=current_music_query if is_direct else "",
                    hold=deck_hold["A"],
                )
        elif path == "/play":
            safe, _ = _resolve_sound_path(body.get("filename", ""))
            if not safe:
                self._send_error_json(400, "Invalid filename")
                return
            trigger_sound(safe)
        elif path == "/stop_sound":
            safe, _ = _resolve_sound_path(body.get("filename", ""))
            if safe:
                with audio_lock:
                    active_sounds[:] = [s for s in active_sounds if s["name"] != safe]
        elif path == "/stop_all":
            cancel_smart_mix()
            stop_playlist_automix()
            with audio_lock:
                active_sounds.clear()
            stop_music_stream(clear_track_id=True)
            stop_deck_b_stream(clear_info=True)
        elif path == "/stop_music":
            cancel_smart_mix()
            stop_playlist_automix()
            stop_music_stream(clear_track_id=True)
        elif path == "/deck_b_play":
            title = str(body.get("title", ""))[:200]
            artist = str(body.get("artist", ""))[:200]
            art = str(body.get("art", ""))[:500]
            try:
                dur = max(0.0, float(body.get("duration") or 0.0))
                if not math.isfinite(dur):
                    dur = 0.0
            except (TypeError, ValueError):
                dur = 0.0
            url = str(body.get("url", ""))[:500]
            q_raw = str(body.get("query") or "").strip()[:250]
            q = q_raw if q_raw else f"{artist} - {title} audio".strip(" -")
            if q_raw and not title:
                title = q_raw
            start_deck_b_stream(q, initial_pos_sec=0.0, title=title, artist=artist, art=art, duration=dur, direct_url=url)
        elif path == "/deck_b_toggle_pause":
            if deck_b_proc is not None or not deck_b_pcm_queue.empty():
                if "paused" in body:
                    deck_b_paused = bool(body["paused"])
                else:
                    deck_b_paused = not deck_b_paused
        elif path == "/decks_sync_toggle":
            if "paused" in body:
                target_paused = bool(body["paused"])
            else:
                target_paused = (not music_paused) and (not deck_b_paused)
            music_paused = target_paused
            deck_b_paused = target_paused
        elif path == "/deck_b_stop":
            cancel_smart_mix()
            stop_playlist_automix()
            stop_deck_b_stream(clear_info=True)
        elif path == "/record_start":
            fmt = str(body.get("format", "wav")).strip().lower()
            if fmt not in ("wav", "mp3"):
                self._send_error_json(400, "Invalid recording format (use wav or mp3)")
                return
            start_mix_recording(fmt=fmt, include_mic=bool(body.get("include_mic", False)))
        elif path == "/record_stop":
            stop_mix_recording()
        elif path == "/open_recordings":
            open_recordings_folder()
        elif path == "/export_mix_video":
            aspect = str(body.get("aspect", "vertical")).strip().lower()
            audio_path = str(body.get("audio_path", "")).strip()
            start_mix_video_export(aspect=aspect, audio_path=audio_path)
        elif path == "/export_music_fx":
            fmt = str(body.get("format", "")).strip().lower()
            if fmt not in ("wav", "mp3", "vertical", "landscape"):
                self._send_error_json(400, "Invalid export format (use wav, mp3, vertical or landscape)")
                return
            start_music_fx_export(fmt)
        elif path == "/open_last_video":
            open_last_video_file()
        elif path == "/open_bug_log":
            open_bug_log_file()
        elif path == "/playlist_automix":
            if body.get("enabled") is False or (body.get("enabled") is None and automix_active):
                stop_playlist_automix()
            else:
                start_playlist_automix()
        elif path == "/playlist_automix_next":
            if automix_active:
                automix_force_next.set()
        elif path == "/smart_mix":
            try:
                fade_s = float(body.get("fade", 6.0))
            except (TypeError, ValueError):
                fade_s = 6.0
            start_smart_mix(
                a_at_raw=body.get("a_at", ""),
                b_from_raw=body.get("b_from", ""),
                fade_sec=fade_s,
            )
        elif path == "/crossfade_to":
            try:
                tgt = max(0.0, min(1.0, float(body.get("target", 0.5))))
                secs = max(0.2, min(15.0, float(body.get("seconds", 3.0))))
            except (TypeError, ValueError):
                self._send_error_json(400, "Invalid crossfade parameters")
                return
            start_v = float(config.get("crossfader", 0.5))
            threading.Thread(
                target=lambda: _smooth_crossfade(start_v, tgt, duration_sec=secs),
                daemon=True,
            ).start()
        elif path == "/deck_b_seek":
            try:
                if "delta" in body:
                    d = float(body.get("delta") or 0.0)
                    if not math.isfinite(d):
                        raise ValueError()
                    sec = max(0.0, deck_b_pos + d)
                else:
                    s = float(body.get("seconds") or 0.0)
                    if not math.isfinite(s):
                        raise ValueError()
                    sec = max(0.0, s)
            except (TypeError, ValueError):
                self._send_error_json(400, "Invalid seek value")
                return
            if deck_b_title:
                is_direct = deck_b_query.startswith("http")
                start_deck_b_stream(
                    "" if is_direct else deck_b_query,
                    initial_pos_sec=sec,
                    title=deck_b_title,
                    artist=deck_b_artist,
                    art=deck_b_art,
                    duration=deck_b_duration,
                    direct_url=deck_b_query if is_direct else "",
                    hold=deck_hold["B"],
                )
        elif path == "/loop":
            safe, _ = _resolve_sound_path(body.get("filename", ""))
            if not safe:
                self._send_error_json(400, "Invalid filename")
                return
            with state_lock:
                config.setdefault("loops", {})[safe] = bool(body.get("enabled", False))
            save_config()
        elif path == "/hotkey":
            safe, _ = _resolve_sound_path(body.get("filename", ""))
            if not safe:
                self._send_error_json(400, "Invalid filename")
                return
            hk = str(body.get("hotkey") or "").strip().lower()[:1]
            with state_lock:
                if hk:
                    config.setdefault("hotkeys", {})[safe] = hk
                else:
                    config.setdefault("hotkeys", {}).pop(safe, None)
            save_config()
        elif path == "/rename":
            safe, _ = _resolve_sound_path(body.get("filename", ""))
            if not safe:
                self._send_error_json(400, "Invalid filename")
                return
            lbl = str(body.get("label") or "").strip()[:120]
            with state_lock:
                if lbl:
                    config.setdefault("labels", {})[safe] = lbl
                else:
                    config.setdefault("labels", {}).pop(safe, None)
            save_config()
        elif path == "/delete":
            safe, target = _resolve_sound_path(body.get("filename", ""))
            if not safe or not target:
                self._send_error_json(400, "Invalid filename")
                return
            if os.path.exists(target) and os.path.isfile(target):
                with audio_lock:
                    active_sounds[:] = [s for s in active_sounds if s["name"] != safe]
                audio_cache.pop(safe, None)
                with state_lock:
                    config.setdefault("labels", {}).pop(safe, None)
                    config.setdefault("hotkeys", {}).pop(safe, None)
                    config.setdefault("loops", {}).pop(safe, None)
                save_config()
                _durations_cache["sig"] = None
                try:
                    os.remove(target)
                except OSError as e:
                    self._send_error_json(500, f"Delete failed: {e}")
                    return
        elif path == "/clear_cache":
            audio_cache.clear()
            _durations_cache["sig"] = None
        elif path == "/rescan_devices":
            stream_reset_event.set()
        elif path == "/auto_setup":
            auto_setup_devices(force=True)
            _remember_devices(DEVICE_KINDS)
            save_config()
        elif path == "/check_update":
            check_github_update(async_mode=False)
        elif path == "/apply_update":
            apply_github_update()
        elif path == "/restart_engine":
            self._send_json(build_state())
            _restart_engine_process()
            return
        elif path == "/upload_sound":
            os.makedirs(SOUNDS_DIR, exist_ok=True)
            safe_in = _sanitize_filename(body.get("filename") or "")
            b64 = body.get("data_b64") or ""
            if not safe_in or not isinstance(b64, str) or not b64:
                self._send_error_json(400, "Invalid filename or empty data")
                return
            ext = os.path.splitext(safe_in)[1].lower()
            if ext not in ALLOWED_MEDIA_EXTS:
                self._send_error_json(400, f"Unsupported media extension '{ext}'")
                return
            try:
                raw_bytes = base64.b64decode(b64, validate=True)
            except Exception:
                self._send_error_json(400, "Invalid base64 payload")
                return
            if len(raw_bytes) > MAX_UPLOAD_DECODED:
                self._send_error_json(413, "Decoded media exceeds maximum allowed size")
                return
            if not _verify_media_bytes(raw_bytes, ext):
                self._send_error_json(400, "File content does not match declared media format")
                return
            if ext in ALLOWED_VIDEO_EXTS:
                tmp_fd, tmp_in = tempfile.mkstemp(prefix="sp_up_", suffix=ext)
                out_name, out_p = _unique_sound_path(os.path.splitext(safe_in)[0] + ".mp3")
                if not out_name or not out_p:
                    os.close(tmp_fd)
                    os.unlink(tmp_in)
                    self._send_error_json(400, "Could not allocate safe output filename")
                    return
                tmp_out = out_p + ".tmp.mp3"
                try:
                    with os.fdopen(tmp_fd, "wb") as tf:
                        tf.write(raw_bytes)
                    conv = subprocess.run(
                        [FFMPEG_BIN, "-y", "-i", tmp_in, "-vn", "-ac", "2", "-ar", str(SAMPLE_RATE), "-b:a", "192k", tmp_out],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=60,
                    )
                    if conv.returncode != 0 or not os.path.exists(tmp_out):
                        self._send_error_json(400, "Video audio extraction failed")
                        return
                    os.replace(tmp_out, out_p)
                finally:
                    for p_clean in (tmp_in, tmp_out):
                        if os.path.exists(p_clean):
                            try:
                                os.unlink(p_clean)
                            except OSError:
                                pass
            else:
                out_name, out_p = _unique_sound_path(safe_in)
                if not out_name or not out_p:
                    self._send_error_json(400, "Could not allocate safe output filename")
                    return
                _atomic_write_bytes(out_p, raw_bytes)
            _durations_cache["sig"] = None
        elif path == "/import":
            os.makedirs(SOUNDS_DIR, exist_ok=True)
            paths = body.get("paths", [])
            if not isinstance(paths, list) or len(paths) > 50:
                self._send_error_json(400, "Invalid paths list")
                return
            for p_in in paths:
                if not isinstance(p_in, str) or not os.path.isfile(p_in):
                    continue
                if os.path.getsize(p_in) > MAX_UPLOAD_DECODED:
                    continue
                safe_in = _sanitize_filename(os.path.basename(p_in))
                if not safe_in:
                    continue
                ext = os.path.splitext(safe_in)[1].lower()
                if ext not in ALLOWED_MEDIA_EXTS:
                    continue
                try:
                    with open(p_in, "rb") as rf:
                        head = rf.read(64)
                except OSError:
                    continue
                if not _verify_media_bytes(head, ext):
                    continue
                if ext in ALLOWED_VIDEO_EXTS:
                    out_name, out_p = _unique_sound_path(os.path.splitext(safe_in)[0] + ".mp3")
                    if not out_name or not out_p:
                        continue
                    tmp_out = out_p + ".tmp.mp3"
                    try:
                        conv = subprocess.run(
                            [FFMPEG_BIN, "-y", "-i", p_in, "-vn", "-ac", "2", "-ar", str(SAMPLE_RATE), "-b:a", "192k", tmp_out],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            timeout=60,
                        )
                        if conv.returncode == 0 and os.path.exists(tmp_out):
                            os.replace(tmp_out, out_p)
                    finally:
                        if os.path.exists(tmp_out):
                            try:
                                os.unlink(tmp_out)
                            except OSError:
                                pass
                else:
                    out_name, out_p = _unique_sound_path(safe_in)
                    if not out_name or not out_p:
                        continue
                    with open(p_in, "rb") as rf:
                        _atomic_write_bytes(out_p, rf.read())
            _durations_cache["sig"] = None
        else:
            self._send_error_json(404, f"Unknown endpoint '{path}'")
            return

        self._send_json(build_state())


def _graceful_shutdown(signum=None, frame=None):
    stop_event.set()
    stop_music_stream(clear_track_id=False)
    stop_deck_b_stream(clear_info=False)
    if _http_server is not None:
        threading.Thread(target=_http_server.shutdown, daemon=True).start()


if __name__ == "__main__":
    os.makedirs(SOUNDS_DIR, exist_ok=True)
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _graceful_shutdown)
        except Exception:
            pass
    check_github_update(async_mode=True)
    threading.Thread(target=mixer_worker, daemon=True).start()
    _tidy_recordings()
    threading.Thread(target=spotify_watcher_worker, daemon=True).start()
    restart_sheekbot_sse()
    _http_server = ThreadingHTTPServer(("127.0.0.1", PORT), APIHandler)
    print(f"byk1lla Audio Engine 127.0.0.1:{PORT} aktif", flush=True)
    try:
        _http_server.serve_forever()
    except KeyboardInterrupt:
        _graceful_shutdown()
    finally:
        stop_event.set()
        stop_music_stream(clear_track_id=True)
        stop_deck_b_stream(clear_info=True)
