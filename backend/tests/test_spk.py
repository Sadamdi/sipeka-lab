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
