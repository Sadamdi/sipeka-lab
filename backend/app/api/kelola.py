"""Pengguna, skala penilaian, ubah/hapus unit, impor dari pindai, dan laporan Excel."""

import io
from collections import Counter

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from openpyxl import Workbook
from openpyxl.styles import Font
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import butuh_peran, galat, pengguna_saat_ini
from app.api.spk import UnitIn, _tidak_ada, _unit
from app.core.security import hash_sandi
from app.db.session import get_db
from app.models.scan import FIELDS, ScanPerangkat
from app.models.spk import (
    PERAN,
    HasilWP,
    Kriteria,
    Pengguna,
    Penilaian,
    Periode,
    SkalaPenilaian,
    Unit,
)
from app.services.lab import SKOR_LAB, lab_dari_nama
from app.services.usulan_scan import usulan

router = APIRouter()
ADMIN = butuh_peran("admin")
LAPORAN = butuh_peran("admin", "pimpinan")


class PenggunaIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    nama: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=72)
    peran: str


class PenggunaUbah(BaseModel):
    nama: str | None = None
    password: str | None = Field(default=None, min_length=8, max_length=72)
    peran: str | None = None
    aktif: bool | None = None


def _org(u: Pengguna) -> dict:
    return {"id": u.id, "username": u.username, "nama": u.nama, "peran": u.peran, "aktif": u.aktif}


def _cek_peran(p: str) -> None:
    if p not in PERAN:
        raise galat(400, "NILAI_TIDAK_VALID", f"peran harus salah satu dari {', '.join(PERAN)}")


@router.get("/pengguna", tags=["pengguna"])
def daftar_pengguna(_=Depends(ADMIN), db: Session = Depends(get_db)) -> list[dict]:
    return [_org(u) for u in db.scalars(select(Pengguna).order_by(Pengguna.id))]


@router.post("/pengguna", status_code=201, tags=["pengguna"])
def tambah_pengguna(isi: PenggunaIn, _=Depends(ADMIN), db: Session = Depends(get_db)) -> dict:
    _cek_peran(isi.peran)
    if db.scalar(select(Pengguna).where(Pengguna.username == isi.username)):
        raise galat(409, "KODE_SUDAH_ADA", "username sudah dipakai")
    u = Pengguna(
        username=isi.username,
        nama=isi.nama,
        peran=isi.peran,
        password_hash=hash_sandi(isi.password),
    )
    db.add(u)
    db.commit()
    return _org(u)


@router.patch("/pengguna/{uid}", tags=["pengguna"])
def ubah_pengguna(
    uid: int, isi: PenggunaUbah, saya=Depends(ADMIN), db: Session = Depends(get_db)
) -> dict:
    u = db.get(Pengguna, uid) or _tidak_ada()
    if uid == saya.id and (isi.aktif is False or (isi.peran and isi.peran != "admin")):
        raise galat(409, "TIDAK_BOLEH", "tidak bisa menonaktifkan atau menurunkan akun sendiri")
    if isi.peran:
        _cek_peran(isi.peran)
        u.peran = isi.peran
    if isi.nama:
        u.nama = isi.nama
    if isi.password:
        u.password_hash = hash_sandi(isi.password)
    if isi.aktif is not None:
        u.aktif = isi.aktif
    db.commit()
    return _org(u)


class SkalaIn(BaseModel):
    nilai: int = Field(ge=1, le=5)
    deskripsi: str = Field(max_length=300)


@router.get("/kriteria/{kid}/skala", tags=["skala"])
def lihat_skala(
    kid: int, _=Depends(pengguna_saat_ini), db: Session = Depends(get_db)
) -> list[dict]:
    q = select(SkalaPenilaian).where(SkalaPenilaian.kriteria_id == kid)
    return [
        {"nilai": s.nilai, "deskripsi": s.deskripsi}
        for s in db.scalars(q.order_by(SkalaPenilaian.nilai))
    ]


@router.put("/kriteria/{kid}/skala", tags=["skala"])
def ganti_skala(
    kid: int, isi: list[SkalaIn], _=Depends(ADMIN), db: Session = Depends(get_db)
) -> list[dict]:
    db.get(Kriteria, kid) or _tidak_ada()
    if sorted(s.nilai for s in isi) != [1, 2, 3, 4, 5]:
        raise galat(400, "NILAI_TIDAK_VALID", "skala harus berisi nilai 1 sampai 5")
    for s in db.scalars(select(SkalaPenilaian).where(SkalaPenilaian.kriteria_id == kid)):
        db.delete(s)
    db.flush()
    db.add_all(SkalaPenilaian(kriteria_id=kid, nilai=s.nilai, deskripsi=s.deskripsi) for s in isi)
    db.commit()
    return lihat_skala(kid, None, db)


@router.patch("/unit/{uid}", tags=["unit"])
def ubah_unit(uid: int, isi: UnitIn, _=Depends(ADMIN), db: Session = Depends(get_db)) -> dict:
    u = db.get(Unit, uid) or _tidak_ada()
    if db.scalar(select(Unit).where(Unit.kode_aset == isi.kode_aset, Unit.id != uid)):
        raise galat(409, "KODE_SUDAH_ADA", "kode aset sudah ada")
    for k, v in isi.model_dump().items():
        setattr(u, k, v)
    db.commit()
    return _unit(u)


@router.delete("/unit/{uid}", status_code=204, tags=["unit"])
def nonaktifkan_unit(uid: int, _=Depends(ADMIN), db: Session = Depends(get_db)) -> None:
    """Dinonaktifkan, bukan dihapus, agar riwayat penilaian tetap ada."""
    u = db.get(Unit, uid) or _tidak_ada()
    u.aktif = False
    db.commit()


@router.post("/periode/{pid}/impor-pindai", tags=["unit"])
def impor_pindai(pid: int, user=Depends(ADMIN), db: Session = Depends(get_db)) -> dict:
    """Buat unit dan nilai usulan dari hasil pindai. Nilai yang sudah ada tidak ditimpa."""
    p = db.get(Periode, pid) or _tidak_ada()
    if p.terkunci:
        raise galat(409, "PERIODE_TERKUNCI", "periode sudah dikunci")
    krit = {k.kode: k.id for k in db.scalars(select(Kriteria).where(Kriteria.aktif))}
    ai = [0]
    dibuat = dinilai = 0
    scans = list(
        db.scalars(
            select(ScanPerangkat).order_by(ScanPerangkat.nama_komputer, ScanPerangkat.nomor_seri)
        )
    )
    kembar = Counter(s.nama_komputer for s in scans)
    for s in scans:
        d = {f: str(getattr(s, f) or "") for f in FIELDS}
        h = usulan(d, s.waktu.year)
        c1, c5 = h[2], h[6]
        lab = lab_dari_nama(s.nama_komputer, ai)
        c2, c3, c4 = SKOR_LAB[lab]
        kode = f"PC-{s.id:04d}"
        u = db.scalar(select(Unit).where(Unit.kode_aset == kode))
        if not u:
            nama = s.nama_komputer
            if kembar[nama] > 1:  # banyak PC lab memakai nama komputer yang sama
                nama = f"{nama} ({s.nomor_seri.strip()[-5:] or s.id})"
            u = Unit(
                kode_aset=kode,
                nama=nama,
                lab=lab,
                merek=s.merek,
                model=s.model,
                spesifikasi=f"{s.cpu}; RAM {s.ram_gb} GB; {s.disk}"[:300],
                tahun_pengadaan=h[0] or None,
            )
            db.add(u)
            db.flush()
            dibuat += 1
        for k, v in zip(("C1", "C2", "C3", "C4", "C5"), (c1, c2, c3, c4, c5), strict=True):
            ada = db.scalar(
                select(func.count())
                .select_from(Penilaian)
                .where(
                    Penilaian.periode_id == pid,
                    Penilaian.unit_id == u.id,
                    Penilaian.kriteria_id == krit.get(k, 0),
                )
            )
            if k in krit and not ada:
                db.add(
                    Penilaian(
                        periode_id=pid,
                        unit_id=u.id,
                        kriteria_id=krit[k],
                        nilai=v,
                        sumber="pindai",
                        dinilai_oleh=user.id,
                    )
                )
                dinilai += 1
    db.commit()
    return {"unit_dibuat": dibuat, "nilai_diisi": dinilai}


@router.get("/periode/{pid}/laporan", tags=["laporan"])
def laporan(pid: int, _=Depends(LAPORAN), db: Session = Depends(get_db)) -> Response:
    p = db.get(Periode, pid) or _tidak_ada()
    ks = list(db.scalars(select(Kriteria).where(Kriteria.aktif).order_by(Kriteria.kode)))
    q = (
        select(HasilWP, Unit)
        .join(Unit, Unit.id == HasilWP.unit_id)
        .where(HasilWP.periode_id == pid)
        .order_by(HasilWP.peringkat, Unit.nama)
    )
    baris = db.execute(q).all()
    if not baris:
        raise galat(409, "BELUM_DIHITUNG", "hitung WP dulu sebelum mengunduh laporan")
    nilai = {
        (n.unit_id, n.kriteria_id): n.nilai
        for n in db.scalars(select(Penilaian).where(Penilaian.periode_id == pid))
    }
    wb = Workbook()
    ws = wb.active
    ws.title = "Peringkat"
    ws.append(["Peringkat", "Kode aset", "Nama", "Lab", *[k.kode for k in ks], "S", "V", "Kelas"])
    for h, u in baris:
        teks = [u.kode_aset, u.nama, u.lab]
        teks = ["'" + t if t[:1] in "=+-@" else t for t in teks]
        ws.append(
            [
                h.peringkat,
                *teks,
                *[nilai.get((u.id, k.id)) for k in ks],
                round(h.s, 6),
                round(h.v, 6),
                h.kelas,
            ]
        )
    wk = wb.create_sheet("Kriteria")
    wk.append(["Periode", p.nama])
    wk.append(["Kode", "Nama", "Jenis", "Bobot"])
    for k in ks:
        wk.append([k.kode, k.nama, k.jenis, k.bobot])
    for s in (ws, wk):
        for c in s[1]:
            c.font = Font(bold=True)
        for col, lebar in zip("ABCD", (12, 22, 24, 20), strict=True):
            s.column_dimensions[col].width = lebar
    buf = io.BytesIO()
    wb.save(buf)
    return Response(
        buf.getvalue(),
        headers={"Content-Disposition": f'attachment; filename="peringkat_periode_{pid}.xlsx"'},
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
