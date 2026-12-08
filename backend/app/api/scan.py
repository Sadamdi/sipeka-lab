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


@router.post("/scan")
async def terima(request: Request, db: Session = Depends(get_db)) -> dict:
    form = await request.form()
    _cek(str(form.get("token", "")), get_settings().ingest_token)
    data = {f: str(form.get(f, ""))[:500] for f in FIELDS}
    kunci = f"{data['nomor_seri']}|{data['nama_komputer']}"[:200]
    row = db.scalar(select(ScanPerangkat).where(ScanPerangkat.kunci == kunci))
    if row is None:
        row = ScanPerangkat(kunci=kunci)
        db.add(row)
    for k, v in data.items():
        setattr(row, k, v)
    db.commit()
    return {"status": "tersimpan", "id": row.id}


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
