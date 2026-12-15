"""Terima hasil pindai (token tulis) dan unduh sebagai CSV (token baca)."""
import csv
import io
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.scan import FIELDS, ScanApp, ScanAppHarian, ScanHarian, ScanJam, ScanPerangkat
from app.services.usulan_scan import KOLOM, usulan

router = APIRouter(tags=["scan"])


def _cek(diberikan: str, benar: str) -> None:
    if not benar or not secrets.compare_digest(diberikan.encode(), benar.encode()):
        raise HTTPException(401, "token salah")


def _sandi_unduh(request: Request, token: str) -> str:
    """Sandi unduh data: dari header X-Sandi-Data (utama) atau parameter token (lama)."""
    return request.headers.get("x-sandi-data", "") or token


def _aman(v: object) -> str:
    """Cegah sel CSV dibaca Excel sebagai rumus."""
    s = str(v)
    return "'" + s if s.startswith(("=", "+", "-", "@")) else s


_UMUM = {"", "0", "none", "default string", "to be filled by o.e.m.", "system serial number",
         "ffffffff-ffff-ffff-ffff-ffffffffffff"}


def _bersih(v: str) -> str:
    return "" if v.strip().lower() in _UMUM else v.strip()


def _kunci(d: dict[str, str]) -> str:
    """Identitas perangkat: UUID + serial + MAC + nama. Nilai bawaan pabrik dibuang."""
    bagian = [_bersih(d["uuid"]), _bersih(d["nomor_seri"]), d["mac"].strip(),
              d["nama_komputer"].strip()]
    return "|".join(bagian)[:200]


def _beda_perangkat(row: ScanPerangkat, d: dict[str, str]) -> bool:
    """Kunci sama tetapi model atau CPU berbeda: bukan PC yang sama, jangan ditimpa."""
    return bool(row.model and d["model"] and row.model != d["model"]) or \
        bool(row.cpu and d["cpu"] and row.cpu != d["cpu"])


def _angka(v: str) -> float:
    try:
        return float(v)
    except ValueError:
        return 0.0


def _simpan_jam(db: Session, pid: int, teks: str) -> None:
    """Per jam: jam yang dikirim menimpa, jam lain tetap."""
    sekarang = datetime.now(timezone.utc).strftime("%Y-%m-%d %H")  # noqa: UP017 (Python 3.10)
    baris = {}
    for b in teks[:3_000_000].splitlines():
        p = b.split("|", 5)
        if len(p) == 6 and "2015-01-01 00" <= p[0] <= sekarang:
            baris[p[0]] = p
    if not baris:
        return
    for i in range(0, len(baris), 500):
        db.execute(delete(ScanJam).where(ScanJam.perangkat_id == pid,
                                         ScanJam.jam.in_(list(baris)[i:i + 500])))
    for p in baris.values():
        db.add(ScanJam(perangkat_id=pid, jam=p[0], cpu_giga_siklus=_angka(p[1]),
                       baca_mb=_angka(p[2]), tulis_mb=_angka(p[3]), jaringan_mb=_angka(p[4]),
                       aplikasi_teratas=p[5][:300]))


def _simpan_hari_app(db: Session, pid: int, teks: str) -> None:
    """Pemakaian per aplikasi per hari: tanggal yang dikirim menimpa, tanggal lain tetap."""
    sekarang = datetime.now(timezone.utc).strftime("%Y-%m-%d")  # noqa: UP017 (Python 3.10)
    baris = []
    for b in teks[:5_000_000].splitlines():
        p = b.split("|")
        if len(p) == 6 and "2015-01-01" <= p[0] <= sekarang and p[1]:
            baris.append(p)
    if not baris:
        return
    tanggal = list({p[0] for p in baris})
    db.execute(delete(ScanAppHarian).where(ScanAppHarian.perangkat_id == pid,
                                           ScanAppHarian.tanggal.in_(tanggal)))
    for p in baris:
        db.add(ScanAppHarian(perangkat_id=pid, tanggal=p[0], nama=p[1][:200],
                             jam_aktif=_angka(p[2]), cpu_giga_siklus=_angka(p[3]),
                             baca_mb=_angka(p[4]), tulis_mb=_angka(p[5])))


def _simpan_riwayat(db: Session, pid: int, semua: str, harian: str,
                    hari_app: str = "", per_jam: str = "") -> None:
    """Ganti seluruh catatan aplikasi dan harian komputer ini bila pindai membawa data SRUM."""
    _simpan_hari_app(db, pid, hari_app)
    _simpan_jam(db, pid, per_jam)
    if not semua and not harian:
        return  # pindai tanpa Administrator: jangan hapus riwayat dari pindai sebelumnya
    db.execute(delete(ScanApp).where(ScanApp.perangkat_id == pid))
    for baris in semua[:1_000_000].splitlines():
        p = baris.split("|")
        if len(p) == 5 and p[0]:
            db.add(ScanApp(perangkat_id=pid, nama=p[0][:200], jam_aktif=_angka(p[1]),
                           cpu_giga_siklus=_angka(p[2]), baca_mb=_angka(p[3]),
                           tulis_mb=_angka(p[4])))
    sekarang = datetime.now(timezone.utc).strftime("%Y-%m-%d")  # noqa: UP017 (Python 3.10)
    baru = {}
    for baris in harian[:100_000].splitlines():
        p = baris.split("|")
        if len(p) == 5 and "2015-01-01" <= p[0][:10] <= sekarang:
            baru[p[0][:10]] = p
    if baru:  # riwayat harian menumpuk antar pindai; tanggal yang sama ditimpa
        db.execute(delete(ScanHarian).where(ScanHarian.perangkat_id == pid,
                                            ScanHarian.tanggal.in_(list(baru))))
    for p in baru.values():
        db.add(ScanHarian(perangkat_id=pid, tanggal=p[0][:10], cpu_giga_siklus=_angka(p[1]),
                          baca_mb=_angka(p[2]), tulis_mb=_angka(p[3]), jaringan_mb=_angka(p[4])))


@router.post("/scan")
async def terima(request: Request, db: Session = Depends(get_db)) -> dict:
    form = await request.form()
    _cek(str(form.get("token", "")), get_settings().ingest_token)
    data = {f: str(form.get(f, ""))[:500] for f in FIELDS}
    kunci = _kunci(data)
    row = db.scalar(select(ScanPerangkat).where(ScanPerangkat.kunci == kunci))
    if row is None:  # data lama memakai kunci serial|nama; ambil alih agar tidak dobel
        lama = f"{data['nomor_seri']}|{data['nama_komputer']}"[:200]
        row = db.scalar(select(ScanPerangkat).where(ScanPerangkat.kunci == lama))
        if row is not None:
            row.kunci = kunci
    status = "diperbarui"
    if row is not None and _beda_perangkat(row, data):
        kunci = f"{kunci}#{data['cpu']}|{data['model']}"[:200]
        row = db.scalar(select(ScanPerangkat).where(ScanPerangkat.kunci == kunci))
        status = "perangkat_beda_disimpan_baru"
    if row is None:
        row = ScanPerangkat(kunci=kunci)
        db.add(row)
        status = status if status != "diperbarui" else "baru"
    for k, v in data.items():
        setattr(row, k, v)
    db.flush()
    _simpan_riwayat(db, row.id, str(form.get("srum_semua_app", "")),
                    str(form.get("srum_harian", "")), str(form.get("srum_harian_app", "")),
                    str(form.get("srum_per_jam", "")))
    db.commit()
    return {"status": status, "id": row.id}


@router.get("/scan.csv", response_class=PlainTextResponse)
def unduh(request: Request, db: Session = Depends(get_db), token: str = "") -> str:
    _cek(_sandi_unduh(request, token), get_settings().admin_token)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["id_perangkat", "waktu_utc", *FIELDS, *KOLOM])
    for r in db.scalars(select(ScanPerangkat).order_by(ScanPerangkat.lab, ScanPerangkat.id)):
        data = {f: getattr(r, f) for f in FIELDS}
        w.writerow([r.id, r.waktu, *map(_aman, data.values()),
                    *map(_aman, usulan(data, r.waktu.year))])
    return out.getvalue()


def _csv(kolom: list[str], baris: list[list[object]]) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(kolom)
    for b in baris:
        w.writerow([_aman(x) for x in b])
    return out.getvalue()


@router.get("/scan_app.csv", response_class=PlainTextResponse)
def unduh_app(request: Request, db: Session = Depends(get_db), token: str = "") -> str:
    _cek(_sandi_unduh(request, token), get_settings().admin_token)
    q = select(ScanPerangkat.id, ScanPerangkat.nama_komputer,
               ScanPerangkat.lab, ScanApp.nama, ScanApp.jam_aktif,
               ScanApp.cpu_giga_siklus, ScanApp.baca_mb, ScanApp.tulis_mb).join(
        ScanApp, ScanApp.perangkat_id == ScanPerangkat.id).order_by(
        ScanPerangkat.nama_komputer, ScanApp.jam_aktif.desc())
    return _csv(["id_perangkat", "nama_komputer",
                 "lab", "aplikasi", "jam_aktif_30_hari", "cpu_giga_siklus",
                 "disk_baca_mb", "disk_tulis_mb"], [list(r) for r in db.execute(q)])


@router.get("/scan_harian.csv", response_class=PlainTextResponse)
def unduh_harian(request: Request, db: Session = Depends(get_db), token: str = "") -> str:
    _cek(_sandi_unduh(request, token), get_settings().admin_token)
    q = select(ScanPerangkat.id, ScanPerangkat.nama_komputer,
               ScanPerangkat.lab, ScanHarian.tanggal,
               ScanHarian.cpu_giga_siklus, ScanHarian.baca_mb, ScanHarian.tulis_mb,
               ScanHarian.jaringan_mb).join(
        ScanHarian, ScanHarian.perangkat_id == ScanPerangkat.id).order_by(
        ScanPerangkat.nama_komputer, ScanHarian.tanggal)
    return _csv(["id_perangkat", "nama_komputer",
                 "lab", "tanggal", "cpu_giga_siklus", "disk_baca_mb",
                 "disk_tulis_mb", "jaringan_mb"], [list(r) for r in db.execute(q)])


@router.get("/scan_app_harian.csv", response_class=PlainTextResponse)
def unduh_app_harian(request: Request, db: Session = Depends(get_db), token: str = "") -> str:
    _cek(_sandi_unduh(request, token), get_settings().admin_token)
    q = select(ScanPerangkat.id, ScanPerangkat.nama_komputer,
               ScanPerangkat.lab, ScanAppHarian.tanggal,
               ScanAppHarian.nama, ScanAppHarian.jam_aktif, ScanAppHarian.cpu_giga_siklus,
               ScanAppHarian.baca_mb, ScanAppHarian.tulis_mb).join(
        ScanAppHarian, ScanAppHarian.perangkat_id == ScanPerangkat.id).order_by(
        ScanPerangkat.nama_komputer, ScanAppHarian.tanggal, ScanAppHarian.jam_aktif.desc())
    return _csv(["id_perangkat", "nama_komputer",
                 "lab", "tanggal", "aplikasi", "jam_aktif", "cpu_giga_siklus",
                 "disk_baca_mb", "disk_tulis_mb"], [list(r) for r in db.execute(q)])


@router.get("/scan_jam.csv", response_class=PlainTextResponse)
def unduh_jam(request: Request, db: Session = Depends(get_db), token: str = "") -> str:
    _cek(_sandi_unduh(request, token), get_settings().admin_token)
    q = select(ScanPerangkat.id, ScanPerangkat.nama_komputer, ScanPerangkat.lab, ScanJam.jam,
               ScanJam.cpu_giga_siklus, ScanJam.baca_mb, ScanJam.tulis_mb, ScanJam.jaringan_mb,
               ScanJam.aplikasi_teratas).join(
        ScanJam, ScanJam.perangkat_id == ScanPerangkat.id).order_by(
        ScanPerangkat.id, ScanJam.jam)
    return _csv(["id_perangkat", "nama_komputer", "lab", "jam", "cpu_giga_siklus", "disk_baca_mb",
                 "disk_tulis_mb", "jaringan_mb", "aplikasi_teratas"],
                [list(r) for r in db.execute(q)])
