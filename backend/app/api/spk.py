"""Kriteria, unit, periode, penilaian, hitung WP, dan hasil peringkat."""

from datetime import date

import numpy as np
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.api.deps import butuh_peran, galat, pengguna_saat_ini
from app.db.session import get_db
from app.models.spk import HasilWP, Kriteria, Penilaian, Periode, Unit
from app.services.wp import COST, hitung_wp, normalisasi_bobot
from app.services.wp import Kriteria as KriteriaWP

router = APIRouter(tags=["spk"])
ADMIN = butuh_peran("admin")
TULIS = butuh_peran("admin", "penilai")
MAKS_KRITERIA = 6


def _krit(k: Kriteria) -> dict:
    return {
        "id": k.id,
        "kode": k.kode,
        "nama": k.nama,
        "jenis": k.jenis,
        "bobot": k.bobot,
        "aktif": k.aktif,
    }


class KriteriaIn(BaseModel):
    kode: str
    nama: str
    jenis: str = "benefit"
    bobot: float = 0


@router.get("/kriteria")
def daftar_kriteria(_=Depends(pengguna_saat_ini), db: Session = Depends(get_db)) -> list[dict]:
    return [_krit(k) for k in db.scalars(select(Kriteria).order_by(Kriteria.kode))]


@router.post("/kriteria", status_code=201)
def tambah_kriteria(isi: KriteriaIn, _=Depends(ADMIN), db: Session = Depends(get_db)) -> dict:
    if isi.jenis not in ("benefit", "cost"):
        raise galat(400, "NILAI_TIDAK_VALID", "jenis harus benefit atau cost")
    if db.scalar(select(func.count()).select_from(Kriteria).where(Kriteria.aktif)) >= MAKS_KRITERIA:
        raise galat(400, "NILAI_TIDAK_VALID", f"maksimal {MAKS_KRITERIA} kriteria aktif")
    if db.scalar(select(Kriteria).where(Kriteria.kode == isi.kode)):
        raise galat(409, "KODE_SUDAH_ADA", "kode kriteria sudah ada")
    k = Kriteria(kode=isi.kode, nama=isi.nama, jenis=isi.jenis, bobot=isi.bobot)
    db.add(k)
    db.commit()
    return _krit(k)


@router.patch("/kriteria/{kid}")
def ubah_kriteria(kid: int, isi: dict, _=Depends(ADMIN), db: Session = Depends(get_db)) -> dict:
    k = db.get(Kriteria, kid) or _tidak_ada()
    for f in ("nama", "jenis", "bobot", "aktif"):
        if f in isi:
            if f == "jenis" and isi[f] not in ("benefit", "cost"):
                raise galat(400, "NILAI_TIDAK_VALID", "jenis harus benefit atau cost")
            setattr(k, f, isi[f])
    db.commit()
    return _krit(k)


@router.delete("/kriteria/{kid}", status_code=204)
def hapus_kriteria(kid: int, _=Depends(ADMIN), db: Session = Depends(get_db)) -> None:
    k = db.get(Kriteria, kid) or _tidak_ada()
    if db.scalar(select(func.count()).select_from(Penilaian).where(Penilaian.kriteria_id == kid)):
        raise galat(409, "SUDAH_DIPAKAI", "kriteria sudah dipakai penilaian; nonaktifkan saja")
    db.delete(k)
    db.commit()


@router.get("/kriteria/bobot")
def lihat_bobot(_=Depends(pengguna_saat_ini), db: Session = Depends(get_db)) -> dict:
    ks = list(db.scalars(select(Kriteria).where(Kriteria.aktif).order_by(Kriteria.kode)))
    total = sum(k.bobot for k in ks)
    return {
        "total": total,
        "valid": abs(total - 100) < 1e-6,
        "bobot": [
            {"kode": k.kode, "bobot": k.bobot, "normal": (k.bobot / total) if total else 0}
            for k in ks
        ],
    }


@router.put("/kriteria/bobot")
def ganti_bobot(isi: list[dict], _=Depends(ADMIN), db: Session = Depends(get_db)) -> dict:
    if abs(sum(float(i.get("bobot", 0)) for i in isi) - 100) > 1e-6:
        raise galat(400, "BOBOT_BUKAN_100", "total bobot harus tepat 100")
    peta = {k.kode: k for k in db.scalars(select(Kriteria))}
    for i in isi:
        if i.get("kode") not in peta:
            raise galat(404, "TIDAK_ADA", f"kriteria {i.get('kode')} tidak ada")
        peta[i["kode"]].bobot = float(i["bobot"])
    db.commit()
    return lihat_bobot(None, db)


def _tidak_ada():
    raise galat(404, "TIDAK_ADA", "data tidak ditemukan")


class UnitIn(BaseModel):
    kode_aset: str
    nama: str
    lab: str = ""
    merek: str = ""
    model: str = ""
    spesifikasi: str = ""
    tahun_pengadaan: int | None = None


def _unit(u: Unit) -> dict:
    return {
        c: getattr(u, c)
        for c in (
            "id",
            "kode_aset",
            "nama",
            "lab",
            "merek",
            "model",
            "spesifikasi",
            "tahun_pengadaan",
            "aktif",
        )
    }


@router.get("/unit")
def daftar_unit(
    lab: str = "", q: str = "", _=Depends(pengguna_saat_ini), db: Session = Depends(get_db)
) -> dict:
    s = select(Unit).order_by(Unit.lab, Unit.nama)
    if lab:
        s = s.where(Unit.lab == lab)
    if q:
        s = s.where(Unit.nama.ilike(f"%{q}%") | Unit.kode_aset.ilike(f"%{q}%"))
    data = [_unit(u) for u in db.scalars(s)]
    return {"data": data, "total": len(data), "halaman": 1}


@router.post("/unit", status_code=201)
def tambah_unit(isi: UnitIn, _=Depends(TULIS), db: Session = Depends(get_db)) -> dict:
    if db.scalar(select(Unit).where(Unit.kode_aset == isi.kode_aset)):
        raise galat(409, "KODE_SUDAH_ADA", "kode aset sudah ada")
    u = Unit(**isi.model_dump())
    db.add(u)
    db.commit()
    return _unit(u)


class PeriodeIn(BaseModel):
    nama: str
    mulai: date | None = None
    selesai: date | None = None


def _periode(p: Periode) -> dict:
    return {
        "id": p.id,
        "nama": p.nama,
        "mulai": p.mulai,
        "selesai": p.selesai,
        "terkunci": p.terkunci,
    }


@router.get("/periode")
def daftar_periode(_=Depends(pengguna_saat_ini), db: Session = Depends(get_db)) -> list[dict]:
    return [_periode(p) for p in db.scalars(select(Periode).order_by(Periode.id))]


@router.post("/periode", status_code=201)
def tambah_periode(isi: PeriodeIn, _=Depends(ADMIN), db: Session = Depends(get_db)) -> dict:
    if db.scalar(select(Periode).where(Periode.nama == isi.nama)):
        raise galat(409, "KODE_SUDAH_ADA", "nama periode sudah ada")
    p = Periode(**isi.model_dump())
    db.add(p)
    db.commit()
    return _periode(p)


@router.post("/periode/{pid}/kunci")
def kunci_periode(pid: int, _=Depends(ADMIN), db: Session = Depends(get_db)) -> dict:
    p = db.get(Periode, pid) or _tidak_ada()
    p.terkunci = True
    db.commit()
    return _periode(p)


@router.put("/periode/{pid}/penilaian/{uid}")
def isi_penilaian(
    pid: int, uid: int, nilai: dict[str, int], user=Depends(TULIS), db: Session = Depends(get_db)
) -> dict:
    p = db.get(Periode, pid) or _tidak_ada()
    if p.terkunci:
        raise galat(409, "PERIODE_TERKUNCI", "periode sudah dikunci")
    if not db.get(Unit, uid):
        _tidak_ada()
    peta = {k.kode: k for k in db.scalars(select(Kriteria).where(Kriteria.aktif))}
    for kode, v in nilai.items():
        if kode not in peta or not 1 <= v <= 5:
            raise galat(
                400,
                "NILAI_TIDAK_VALID",
                f"{kode}: nilai harus bilangan bulat 1-5 pada kriteria aktif",
            )
    for kode, v in nilai.items():
        baris = db.scalar(
            select(Penilaian).where(
                Penilaian.periode_id == pid,
                Penilaian.unit_id == uid,
                Penilaian.kriteria_id == peta[kode].id,
            )
        )
        if baris:
            baris.nilai, baris.dinilai_oleh = v, user.id
        else:
            db.add(
                Penilaian(
                    periode_id=pid,
                    unit_id=uid,
                    kriteria_id=peta[kode].id,
                    nilai=v,
                    dinilai_oleh=user.id,
                )
            )
    db.commit()
    return _nilai_unit(db, pid, uid)


def _nilai_unit(db: Session, pid: int, uid: int) -> dict:
    q = (
        select(Kriteria.kode, Penilaian.nilai)
        .join(Penilaian, Penilaian.kriteria_id == Kriteria.id)
        .where(Penilaian.periode_id == pid, Penilaian.unit_id == uid)
    )
    return {"periode_id": pid, "unit_id": uid, "nilai": {kode: n for kode, n in db.execute(q)}}


@router.get("/periode/{pid}/penilaian")
def daftar_penilaian(
    pid: int,
    unit_id: int | None = None,
    _=Depends(pengguna_saat_ini),
    db: Session = Depends(get_db),
) -> list[dict]:
    uids = (
        [unit_id]
        if unit_id
        else sorted(
            {r[0] for r in db.execute(select(Penilaian.unit_id).where(Penilaian.periode_id == pid))}
        )
    )
    return [_nilai_unit(db, pid, u) for u in uids]


@router.post("/periode/{pid}/hitung")
def hitung(pid: int, _=Depends(TULIS), db: Session = Depends(get_db)) -> dict:
    db.get(Periode, pid) or _tidak_ada()
    ks = list(db.scalars(select(Kriteria).where(Kriteria.aktif).order_by(Kriteria.kode)))
    if not ks:
        raise galat(409, "TIDAK_ADA_KRITERIA", "belum ada kriteria aktif")
    if abs(sum(k.bobot for k in ks) - 100) > 1e-6:
        raise galat(400, "BOBOT_BUKAN_100", "total bobot kriteria aktif harus 100")
    nilai: dict[int, dict[int, int]] = {}
    for uid, kid, n in db.execute(
        select(Penilaian.unit_id, Penilaian.kriteria_id, Penilaian.nilai).where(
            Penilaian.periode_id == pid
        )
    ):
        nilai.setdefault(uid, {})[kid] = n
    if not nilai:
        raise galat(409, "BELUM_DINILAI", "belum ada penilaian pada periode ini")
    kurang = [u for u, d in nilai.items() if any(k.id not in d for k in ks)]
    aktif = set(db.scalars(select(Unit.id).where(Unit.aktif)))
    kurang += sorted(aktif - set(nilai))  # unit aktif yang belum punya nilai sama sekali
    if kurang:
        raise galat(
            409, "BELUM_DINILAI", f"{len(kurang)} unit belum dinilai penuh (id: {kurang[:5]})"
        )
    kw = [KriteriaWP(k.kode, k.bobot, COST if k.jenis == "cost" else "benefit") for k in ks]
    hasil = hitung_wp(kw, {str(u): [float(d[k.id]) for k in ks] for u, d in nilai.items()})
    batas = np.quantile([h.v for h in hasil], [1 / 3, 2 / 3])
    db.execute(delete(HasilWP).where(HasilWP.periode_id == pid))
    for h in hasil:
        kelas = (
            "tinggi"
            if h.v >= batas[1] - 1e-12
            else "sedang"
            if h.v >= batas[0] - 1e-12
            else "rendah"
        )
        db.add(
            HasilWP(
                periode_id=pid, unit_id=int(h.id), s=h.s, v=h.v, peringkat=h.peringkat, kelas=kelas
            )
        )
    db.commit()
    return {"periode_id": pid, "dihitung": len(hasil)}


def _bobot_normal(db: Session) -> dict[str, float]:
    ks = list(db.scalars(select(Kriteria).where(Kriteria.aktif).order_by(Kriteria.kode)))
    return dict(
        zip(
            (k.kode for k in ks),
            normalisasi_bobot([KriteriaWP(k.kode, k.bobot) for k in ks]) if ks else [],
            strict=True,
        )
    )


@router.get("/periode/{pid}/hasil")
def hasil(pid: int, _=Depends(pengguna_saat_ini), db: Session = Depends(get_db)) -> dict:
    db.get(Periode, pid) or _tidak_ada()
    q = (
        select(HasilWP, Unit)
        .join(Unit, Unit.id == HasilWP.unit_id)
        .where(HasilWP.periode_id == pid)
        .order_by(HasilWP.peringkat, Unit.nama)
    )
    data = [
        {
            "peringkat": h.peringkat,
            "unit_id": u.id,
            "nama": u.nama,
            "lab": u.lab,
            "s": h.s,
            "v": h.v,
            "kelas": h.kelas,
        }
        for h, u in db.execute(q)
    ]
    return {"periode_id": pid, "bobot": _bobot_normal(db), "data": data}


@router.get("/periode/{pid}/hasil/{uid}")
def hasil_unit(
    pid: int, uid: int, _=Depends(pengguna_saat_ini), db: Session = Depends(get_db)
) -> dict:
    h = (
        db.scalar(select(HasilWP).where(HasilWP.periode_id == pid, HasilWP.unit_id == uid))
        or _tidak_ada()
    )
    ks = list(db.scalars(select(Kriteria).where(Kriteria.aktif).order_by(Kriteria.kode)))
    w = _bobot_normal(db)
    n = _nilai_unit(db, pid, uid)["nilai"]
    rincian = [
        {
            "kode": k.kode,
            "jenis": k.jenis,
            "nilai": n.get(k.kode),
            "w_normal": w[k.kode],
            "pangkat": w[k.kode] * (-1 if k.jenis == "cost" else 1),
            "faktor": n[k.kode] ** (w[k.kode] * (-1 if k.jenis == "cost" else 1)),
        }
        for k in ks
        if k.kode in n
    ]
    return {
        "unit_id": uid,
        "peringkat": h.peringkat,
        "s": h.s,
        "v": h.v,
        "kelas": h.kelas,
        "rincian": rincian,
    }
