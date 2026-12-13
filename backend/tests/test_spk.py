import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_sandi
from app.db.seed import KRITERIA
from app.db.session import Base, get_db
from app.main import app
from app.models.spk import Kriteria, Pengguna


@pytest.fixture
def c():
    eng = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(eng)
    sesi = sessionmaker(bind=eng)
    with sesi() as db:
        for peran in ("admin", "penilai", "pimpinan"):
            db.add(
                Pengguna(
                    username=peran,
                    nama=peran.title(),
                    peran=peran,
                    password_hash=hash_sandi("rahasia1"),
                )
            )
        for kode, nama, jenis, bobot in KRITERIA:
            db.add(Kriteria(kode=kode, nama=nama, jenis=jenis, bobot=bobot))
        db.commit()

    def dep():
        with sesi() as d:
            yield d

    app.dependency_overrides[get_db] = dep
    yield TestClient(app)
    app.dependency_overrides.clear()


def masuk(c, peran):
    r = c.post("/api/auth/login", json={"username": peran, "password": "rahasia1"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_login_gagal_dan_peran(c):
    assert (
        c.post("/api/auth/login", json={"username": "admin", "password": "salah"}).status_code
        == 401
    )
    assert c.get("/api/kriteria").status_code == 401
    h = masuk(c, "pimpinan")
    assert c.get("/api/auth/saya", headers=h).json()["peran"] == "pimpinan"
    r = c.post("/api/kriteria", headers=h, json={"kode": "C6", "nama": "x"})
    assert r.status_code == 403 and r.json()["kode"] == "PERAN_TIDAK_BERHAK"


def test_bobot_harus_100(c):
    h = masuk(c, "admin")
    r = c.put("/api/kriteria/bobot", headers=h, json=[{"kode": "C1", "bobot": 50}])
    assert r.status_code == 400 and r.json()["kode"] == "BOBOT_BUKAN_100"
    r = c.put(
        "/api/kriteria/bobot",
        headers=h,
        json=[
            {"kode": "C1", "bobot": 20},
            {"kode": "C2", "bobot": 20},
            {"kode": "C3", "bobot": 20},
            {"kode": "C4", "bobot": 20},
            {"kode": "C5", "bobot": 20},
        ],
    )
    assert r.status_code == 200 and r.json()["valid"]


def test_alur_hitung_dan_hasil(c):
    adm, pen, pim = masuk(c, "admin"), masuk(c, "penilai"), masuk(c, "pimpinan")
    pid = c.post("/api/periode", headers=adm, json={"nama": "Ganjil 2026/2027"}).json()["id"]
    uid = [
        c.post(
            "/api/unit", headers=pen, json={"kode_aset": f"A{i}", "nama": f"PC{i}", "lab": "Lab"}
        ).json()["id"]
        for i in range(3)
    ]
    assert c.post(f"/api/periode/{pid}/hitung", headers=pen).json()["kode"] == "BELUM_DINILAI"
    nilai = [
        {"C1": 4, "C2": 3, "C3": 5, "C4": 5, "C5": 1},
        {"C1": 3, "C2": 3, "C3": 2, "C4": 3, "C5": 3},
        {"C1": 3, "C2": 3, "C3": 2, "C4": 3, "C5": 3},
    ]
    for u, n in zip(uid, nilai, strict=True):
        assert c.put(f"/api/periode/{pid}/penilaian/{u}", headers=pen, json=n).status_code == 200
    assert (
        c.put(f"/api/periode/{pid}/penilaian/{uid[0]}", headers=pen, json={"C1": 9}).json()["kode"]
        == "NILAI_TIDAK_VALID"
    )
    # unit aktif tanpa nilai sama sekali tidak boleh diam-diam dilewati
    baru = c.post(
        "/api/unit", headers=pen, json={"kode_aset": "Z9", "nama": "PC9", "lab": "Lab"}
    ).json()["id"]
    assert c.post(f"/api/periode/{pid}/hitung", headers=pen).json()["kode"] == "BELUM_DINILAI"
    c.delete(f"/api/unit/{baru}", headers=adm)
    assert (
        c.put(f"/api/periode/{pid}/penilaian/{uid[0]}", headers=pim, json={"C1": 3}).status_code
        == 403
    )
    assert c.post(f"/api/periode/{pid}/hitung", headers=pen).json()["dihitung"] == 3
    r = c.get(f"/api/periode/{pid}/hasil", headers=pim).json()
    assert [d["peringkat"] for d in r["data"]] == [1, 2, 2] and r["data"][0]["nama"] == "PC0"
    assert r["bobot"]["C1"] == pytest.approx(0.3)
    assert sum(d["v"] for d in r["data"]) == pytest.approx(1.0)
    detail = c.get(f"/api/periode/{pid}/hasil/{uid[0]}", headers=pim).json()
    assert detail["rincian"][4]["pangkat"] < 0
    c.post(f"/api/periode/{pid}/kunci", headers=adm)
    assert (
        c.put(f"/api/periode/{pid}/penilaian/{uid[0]}", headers=pen, json={"C1": 3}).json()["kode"]
        == "PERIODE_TERKUNCI"
    )


def test_tambah_kriteria_tanpa_ubah_kode(c):
    adm = masuk(c, "admin")
    assert (
        c.post("/api/kriteria", headers=adm, json={"kode": "C6", "nama": "Suku cadang"}).status_code
        == 201
    )
    assert (
        c.post("/api/kriteria", headers=adm, json={"kode": "C7", "nama": "x"}).json()["kode"]
        == "NILAI_TIDAK_VALID"
    )
    assert (
        c.post("/api/kriteria", headers=adm, json={"kode": "C6", "nama": "x"}).json()["kode"]
        == "NILAI_TIDAK_VALID"
    )


def test_kelola_impor_laporan_model_prediksi(c, monkeypatch):
    from app.core.config import get_settings

    adm, pim = masuk(c, "admin"), masuk(c, "pimpinan")
    r = c.post(
        "/api/pengguna",
        headers=adm,
        json={"username": "baru", "nama": "B", "password": "rahasia12", "peran": "penilai"},
    )
    assert r.status_code == 201 and c.get("/api/pengguna", headers=pim).status_code == 403
    skala = [{"nilai": i, "deskripsi": f"tingkat {i}"} for i in range(1, 6)]
    assert len(c.put("/api/kriteria/1/skala", headers=adm, json=skala).json()) == 5
    assert c.put("/api/kriteria/1/skala", headers=adm, json=skala[:4]).status_code == 400

    monkeypatch.setattr(get_settings(), "ingest_token", "tulis")
    for i in range(12):
        c.post(
            "/api/scan",
            data={
                "token": "tulis",
                "nama_komputer": f"NETWORK{i:02d}",
                "nomor_seri": str(i),
                "tanggal_bios": "2021-01-01",
            },
        )
    pid = c.post("/api/periode", headers=adm, json={"nama": "P"}).json()["id"]
    assert c.post(f"/api/periode/{pid}/impor-pindai", headers=adm).json()["unit_dibuat"] == 12
    assert c.post(f"/api/periode/{pid}/impor-pindai", headers=adm).json()["nilai_diisi"] == 0
    unit = c.get("/api/unit", headers=adm).json()["data"]
    for n, u in enumerate(unit):  # variasikan agar ketiga kelas terisi
        c.put(f"/api/periode/{pid}/penilaian/{u['id']}", headers=adm, json={"C1": 1 + n % 3 * 2})
    assert c.post(f"/api/periode/{pid}/hitung", headers=adm).status_code == 200
    x = c.get(f"/api/periode/{pid}/laporan", headers=pim)
    assert x.status_code == 200 and x.content[:2] == b"PK"

    r = c.post(
        "/api/model/latih",
        headers=adm,
        json={"periode_id": pid, "split": "70:30", "random_state": 109},
    )
    assert r.status_code == 201, r.text
    assert {m["model"] for m in r.json()} == {"Decision Tree", "Backpropagation"}
    mid = r.json()[0]["id"]
    p = c.post(
        "/api/prediksi",
        headers=pim,
        json={"model_id": mid, "nilai": {"C1": 5, "C2": 3, "C3": 4, "C4": 3, "C5": 1}},
    )
    assert p.status_code == 200 and p.json()["label"] in ("rendah", "sedang", "tinggi")
    assert len(c.get("/api/prediksi/log", headers=adm).json()) == 1
