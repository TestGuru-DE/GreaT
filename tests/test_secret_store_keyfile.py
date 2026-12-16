"""Schlüsseldatei für gespeicherte Geheimnisse: sicher und ohne Wettlauf anlegen.

- angelegt mit os.open, O_EXCL und Modus 0o600 (nie mit offeneren Rechten)
- gleichzeitige erste Zugriffe erhalten denselben Schlüssel
"""
import os
import threading

from app import secret_store


def test_key_file_created_exclusively_with_mode_600(tmp_path, monkeypatch):
    monkeypatch.delenv("GREAT_SECRET_KEY", raising=False)
    monkeypatch.setattr(secret_store, "_key_file", lambda: tmp_path / "great_secret.key")
    calls = []
    real_open = os.open

    def spy(path, flags, mode=0o777, *a, **kw):
        calls.append((str(path), flags, mode))
        return real_open(path, flags, mode, *a, **kw)

    monkeypatch.setattr(secret_store.os, "open", spy)
    key = secret_store._load_key()
    assert (tmp_path / "great_secret.key").read_bytes().strip() == key
    created = [c for c in calls if c[0].endswith("great_secret.key") and c[1] & os.O_CREAT]
    assert created, "Schlüsseldatei muss über os.open angelegt werden"
    assert created[0][1] & os.O_EXCL
    assert created[0][2] == 0o600


def test_concurrent_first_use_yields_one_key(tmp_path, monkeypatch):
    monkeypatch.delenv("GREAT_SECRET_KEY", raising=False)
    monkeypatch.setattr(secret_store, "_key_file", lambda: tmp_path / "great_secret.key")
    barrier = threading.Barrier(2, timeout=1)
    real_generate = secret_store.Fernet.generate_key

    def slow_generate():
        try:
            barrier.wait()  # beide Threads haben "keine Datei" gesehen
        except threading.BrokenBarrierError:
            pass
        return real_generate()

    monkeypatch.setattr(secret_store.Fernet, "generate_key", staticmethod(slow_generate))
    keys = []
    threads = [threading.Thread(target=lambda: keys.append(secret_store._load_key())) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(keys) == 2
    assert keys[0] == keys[1]
    assert (tmp_path / "great_secret.key").read_bytes().strip() == keys[0]
