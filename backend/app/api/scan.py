"""Terima hasil pindai (token tulis) dan unduh sebagai CSV (token baca)."""
import csv
import io
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.scan import FIELDS, ScanPerangkat
from app.services.usulan_scan import KOLOM, usulan

router = APIRouter(tags=["scan"])


def _cek(diberikan: str, benar: str) -> None:
    if not benar or not secrets.compare_digest(diberikan.encode(), benar.encode()):
        raise HTTPException(401, "token salah")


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
    db.commit()
    return {"status": status, "id": row.id}


@router.get("/scan.csv", response_class=PlainTextResponse)
def unduh(token: str, db: Session = Depends(get_db)) -> str:
    _cek(token, get_settings().admin_token)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["waktu_utc", *FIELDS, *KOLOM])
    for r in db.scalars(select(ScanPerangkat).order_by(ScanPerangkat.lab, ScanPerangkat.id)):
        data = {f: getattr(r, f) for f in FIELDS}
        w.writerow([r.waktu, *map(_aman, data.values()), *map(_aman, usulan(data, r.waktu.year))])
    return out.getvalue()
