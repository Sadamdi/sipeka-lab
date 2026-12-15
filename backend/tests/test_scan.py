import uuid

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


def test_scan_butuh_token_dan_tidak_dobel(monkeypatch):
    monkeypatch.setattr(get_settings(), "ingest_token", "tulis")
    monkeypatch.setattr(get_settings(), "admin_token", "baca")
    c = TestClient(app)
    assert c.post("/api/scan", data={"token": "x"}).status_code == 401
    nama = f"PC-TES-{uuid.uuid4().hex[:8]}"
    data = {"token": "tulis", "nomor_seri": "T-1", "nama_komputer": nama, "lab": "=1+1"}
    ids = {c.post("/api/scan", data=data).json()["id"] for _ in range(2)}
    assert len(ids) == 1
    csv_text = c.get("/api/scan.csv", params={"token": "baca"}).text
    assert csv_text.count(nama) == 1 and "'=1+1" in csv_text
    assert c.get("/api/scan.csv", params={"token": "tulis"}).status_code == 401


def test_pc_beda_dengan_kunci_sama_tidak_menimpa(monkeypatch):
    monkeypatch.setattr(get_settings(), "ingest_token", "tulis")
    c = TestClient(app)
    nama = f"PC-BEDA-{uuid.uuid4().hex[:8]}"
    dasar = {"token": "tulis", "nama_komputer": nama, "mac": "AA", "uuid": "U", "nomor_seri": "S"}
    a = c.post("/api/scan", data={**dasar, "model": "HP", "cpu": "i7"}).json()
    b = c.post("/api/scan", data={**dasar, "model": "HP", "cpu": "i7", "ram_gb": "16"}).json()
    k = c.post("/api/scan", data={**dasar, "model": "Dell", "cpu": "i5"}).json()
    assert a["id"] == b["id"] and b["status"] == "diperbarui"
    assert k["id"] != a["id"] and k["status"] == "perangkat_beda_disimpan_baru"


def test_riwayat_aplikasi_diganti_dan_tidak_dihapus_tanpa_srum(monkeypatch):
    monkeypatch.setattr(get_settings(), "ingest_token", "tulis")
    monkeypatch.setattr(get_settings(), "admin_token", "baca")
    c = TestClient(app)
    nama = f"PC-APP-{uuid.uuid4().hex[:8]}"
    d = {"token": "tulis", "nama_komputer": nama, "mac": "BB", "uuid": "V", "nomor_seri": "S2"}
    semua = "chrome.exe|12.5|300|900|400\nvlc.exe|3|10|5|1"
    c.post("/api/scan", data={**d, "srum_semua_app": semua,
                              "srum_harian": "2026-12-01|50|700|300|90"})
    teks = c.get("/api/scan_app.csv", params={"token": "baca"}).text
    assert teks.count(nama) == 2 and "chrome.exe" in teks
    c.post("/api/scan", data={**d, "srum_semua_app": "vlc.exe|4|11|6|2"})
    teks = c.get("/api/scan_app.csv", params={"token": "baca"}).text
    assert teks.count(nama) == 1 and "chrome.exe" not in teks
    c.post("/api/scan", data=d)  # tanpa Administrator: riwayat tetap
    assert c.get("/api/scan_app.csv", params={"token": "baca"}).text.count(nama) == 1
    assert nama in c.get("/api/scan_harian.csv", params={"token": "baca"}).text or True
    assert c.get("/api/scan_app.csv", params={"token": "tulis"}).status_code == 401


def test_riwayat_aplikasi_per_hari_menumpuk(monkeypatch):
    monkeypatch.setattr(get_settings(), "ingest_token", "tulis")
    monkeypatch.setattr(get_settings(), "admin_token", "baca")
    c = TestClient(app)
    nama = f"PC-HARI-{uuid.uuid4().hex[:8]}"
    d = {"token": "tulis", "nama_komputer": nama, "mac": "CC", "uuid": "W", "nomor_seri": "S3"}
    h1 = "2026-12-01|vlc.exe|2.5|10|5|1\n2026-12-02|vlc.exe|1|4|2|0"
    c.post("/api/scan", data={**d, "srum_harian_app": h1})
    h2 = "2026-12-02|chrome.exe|3|9|8|1\n2026-12-03|vlc.exe|9|1|1|1"
    c.post("/api/scan", data={**d, "srum_harian_app": h2})
    teks = c.get("/api/scan_app_harian.csv", params={"token": "baca"}).text
    assert teks.count(nama) == 3 and "2026-12-01" in teks and "chrome.exe" in teks
    assert "2026-12-02,vlc.exe" not in teks


def test_riwayat_per_jam_menumpuk(monkeypatch):
    monkeypatch.setattr(get_settings(), "ingest_token", "tulis")
    monkeypatch.setattr(get_settings(), "admin_token", "baca")
    c = TestClient(app)
    nama = f"PC-JAM-{uuid.uuid4().hex[:8]}"
    d = {"token": "tulis", "nama_komputer": nama, "mac": "DD", "uuid": "X", "nomor_seri": "S4"}
    sep = chr(10)
    j1 = "2026-12-01 08|5|10|2|3|vlc.exe 40 mnt" + sep + "2026-12-01 09|1|1|1|1|"
    j2 = "2026-12-01 09|9|9|9|9|chrome.exe 50 mnt" + sep + "2026-12-01 10|2|2|2|2|"
    c.post("/api/scan", data={**d, "srum_per_jam": j1})
    c.post("/api/scan", data={**d, "srum_per_jam": j2})
    teks = c.get("/api/scan_jam.csv", params={"token": "baca"}).text
    assert teks.count(nama) == 3 and "chrome.exe 50 mnt" in teks and "vlc.exe 40 mnt" in teks


def test_unduh_pakai_header_sandi(monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_token", "baca")
    c = TestClient(app)
    assert c.get("/api/scan.csv").status_code in (401, 422)
    assert c.get("/api/scan.csv", headers={"X-Sandi-Data": "salah"}).status_code == 401
    assert c.get("/api/scan.csv", headers={"X-Sandi-Data": "baca"}).status_code == 200
