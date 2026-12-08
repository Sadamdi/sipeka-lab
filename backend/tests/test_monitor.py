import base64
import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


def _paket(d: dict) -> str:
    import os as _os

    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives.padding import PKCS7

    kunci = hashlib.pbkdf2_hmac(
        "sha256", get_settings().monitor_token.encode(), b"sipeka-monitor-v1", 1, dklen=64
    )
    aes_k, mac_k = kunci[:32], kunci[32:64]
    iv = _os.urandom(16)
    pt = json.dumps(d).encode()
    padder = PKCS7(128).padder()
    padded = padder.update(pt) + padder.finalize()
    enc = Cipher(algorithms.AES(aes_k), modes.CBC(iv)).encryptor()
    ct = enc.update(padded) + enc.finalize()
    tag = hmac.new(mac_k, iv + ct, hashlib.sha256).digest()
    paket = {"iv": list(iv), "ct": list(ct), "tag": list(tag)}
    return base64.b64encode(json.dumps(paket).encode()).decode()


def test_pulse_butuh_token(monkeypatch):
    monkeypatch.setattr(get_settings(), "monitor_token", "mtoken")
    monkeypatch.setattr(get_settings(), "admin_token", "atoken")
    c = TestClient(app)
    assert c.post("/api/monitor/pulse", json={"token": "salah", "paket": "x"}).status_code == 401
    # paket korup -> 400
    r = c.post("/api/monitor/pulse", json={"token": "mtoken", "paket": "bukan-base64!!"})
    assert r.status_code in (400, 500)


def test_pulse_tersimpan_dan_dashboard_membaca(monkeypatch):
    monkeypatch.setattr(get_settings(), "monitor_token", "mtoken")
    monkeypatch.setattr(get_settings(), "admin_token", "atoken")
    c = TestClient(app)
    d = {
        "machine_id": "abc123",
        "host": "PC-TES",
        "user": "siswa",
        "cpu": {"pakai": 12.5},
        "ram": {"pakai": 40},
        "disk": {"c": {"bebas_gb": 30}},
        "gpu": {"nama": "Intel UHD"},
        "uptime_jam": "5",
        "proses_top": [{"nama": "chrome", "cpu": 3}],
        "jaringan": {"rx_kbps": 12},
        "jam_nyala_minggu": "20",
        "versi_agent": "1.0",
        "tugas": "",
    }
    r = c.post("/api/monitor/pulse", json={"token": "mtoken", "paket": _paket(d)})
    assert r.status_code == 200 and r.json()["ok"] is True
    # pulse kedua menimpa, tidak menambah baris
    c.post("/api/monitor/pulse", json={"token": "mtoken", "paket": _paket(d)})
    daftar = c.get("/api/monitor/pcs", params={"token": "atoken"}).json()["pcs"]
    cocok = [p for p in daftar if p["pc_id"] == "abc123"]
    assert len(cocok) == 1 and cocok[0]["host"] == "PC-TES" and cocok[0]["online"] is True
    # detail (cpu disimpan sebagai teks JSON)
    det = c.get("/api/monitor/pc/abc123", params={"token": "atoken"}).json()
    assert json.loads(det["cpu"])["pakai"] == 12.5
    # statistik
    st = c.get("/api/monitor/statistik", params={"token": "atoken"}).json()
    assert st["total"] >= 1 and st["online"] >= 1
    # hapus
    assert c.delete("/api/monitor/pc/abc123", params={"token": "atoken"}).json()["ok"] is True
    sisa = c.get("/api/monitor/pcs", params={"token": "atoken"}).json()["pcs"]
    assert all(p["pc_id"] != "abc123" for p in sisa)
    # dashboard tanpa token admin -> 401
    assert c.get("/api/monitor/pcs").status_code == 422  # token wajib diisi
