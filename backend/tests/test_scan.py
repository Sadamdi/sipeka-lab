from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


def test_scan_butuh_token_dan_tidak_dobel(monkeypatch):
    monkeypatch.setattr(get_settings(), "ingest_token", "tulis")
    monkeypatch.setattr(get_settings(), "admin_token", "baca")
    c = TestClient(app)
    assert c.post("/api/scan", data={"token": "x"}).status_code == 401
    data = {"token": "tulis", "nomor_seri": "T-1", "nama_komputer": "PC-TES", "lab": "=1+1"}
    ids = {c.post("/api/scan", data=data).json()["id"] for _ in range(2)}
    assert len(ids) == 1
    csv_text = c.get("/api/scan.csv", params={"token": "baca"}).text
    assert csv_text.count("PC-TES") == 1 and "'=1+1" in csv_text
    assert c.get("/api/scan.csv", params={"token": "tulis"}).status_code == 401
