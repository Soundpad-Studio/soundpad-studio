#!/usr/bin/env python3
"""requirements.txt değiştiyse paketleri .venv'e kurar. Numpy'den önce çalışır: yalnız stdlib kullanır."""

import hashlib
import os
import subprocess
import sys

REQUIREMENTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")
MARKER = os.path.join(sys.prefix, ".requirements.sha256")


def ensure() -> bool:
    """Paketler güncelse ya da kurulduysa True. Kurulamazsa uyarır, açılışı durdurmaz."""
    if sys.prefix == sys.base_prefix:
        return True  # .venv dışında (CI, sistem Python'u) kullanıcının paketlerine dokunma
    try:
        with open(REQUIREMENTS, "rb") as f:
            # Satır sonları Windows/Unix checkout'unda farklıdır, değişiklik sayılmaz
            digest = hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()
        if os.path.exists(MARKER):
            with open(MARKER, encoding="ascii") as f:
                if f.read().strip() == digest:
                    return True
        if os.environ.get("SOUNDPAD_DEPS_FAILED") == digest:
            return False  # launcher az önce denedi, motor aynı beklemeyi tekrarlamasın
        print("[deps] requirements.txt degisti, paketler kuruluyor...", flush=True)
        os.environ["SOUNDPAD_DEPS_FAILED"] = digest
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
             "--timeout", "10", "--retries", "1", "-r", REQUIREMENTS],
            check=True, timeout=600,
        )
        del os.environ["SOUNDPAD_DEPS_FAILED"]
        with open(MARKER, "w", encoding="ascii") as f:
            f.write(digest)
        return True
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"[deps] UYARI: paketler kurulamadi, eldekilerle devam ediliyor; sonraki acilista yine denenecek: {e}", flush=True)
        return False


if __name__ == "__main__":
    sys.exit(0 if ensure() else 1)
