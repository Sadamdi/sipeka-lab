"""Ingest telemetri live dari agent-monitor tiap PC (token tulis) dan data untuk dashboard admin.

Agent mengirim JSON terenkripsi (AES-256-GCM, kunci turun dari MONITOR_TOKEN via PBKDF2-SHA256).
Token dibutuhkan di body; tanpa token yang benar semua endpoint menolak.
"""
import base64
import hashlib
import hmac
import json
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.monitor import PcPulse
from app.models.scan import ScanPerangkat

router = APIRouter(tags=["monitor"])

ONLINE_BATAS = 45  # detik tanpa pulse -> dianggap offline


def _kunci_aes() -> bytes:
    """64 byte: 32 kunci AES + 32 kunci HMAC, dari MONITOR_TOKEN (PBKDF2-SHA256, garam tetap)."""
    salt = b"sipeka-monitor-v1"
    return hashlib.pbkdf2_hmac(
        "sha256", get_settings().monitor_token.encode(), salt, 1, dklen=64
    )


def _buka(paket_b64: str) -> dict:
    """Buka paket {iv, ct, tag} base64 (AES-256-CBC + HMAC-SHA256, encrypt-then-MAC)."""
    try:
        paket = json.loads(base64.b64decode(paket_b64))
        kunci = _kunci_aes()
        aes_k, mac_k = kunci[:32], kunci[32:64]
        iv, ct, tag = bytes(paket["iv"]), bytes(paket["ct"]), bytes(paket["tag"])
        if hmac.new(mac_k, iv + ct, hashlib.sha256).digest() != tag:
            raise ValueError("MAC salah")
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.primitives.padding import PKCS7

        dec = Cipher(algorithms.AES(aes_k), modes.CBC(iv)).decryptor()
        pt_padded = dec.update(ct) + dec.finalize()
        unpadder = PKCS7(128).unpadder()
        pt = unpadder.update(pt_padded) + unpadder.finalize()
        return json.loads(pt)
    except Exception as err:
        raise HTTPException(400, "paket tidak valid") from err


def _token_ok(tulisan: str, benar: str) -> None:
    if not benar or not tulisan or not hmac.compare_digest(tulisan.encode(), benar.encode()):
        raise HTTPException(401, "token salah")


def _identitas(d: dict) -> str:
    """Kunci stabil satu PC: host + serial board/BIOS + UUID sistem."""
    for k in ("machine_id", "host"):
        if d.get(k):
            return str(d[k])[:120]
    return "pc-tak-dikenal"


@router.post("/monitor/pulse")
async def pulse(request: Request, db: Session = Depends(get_db)) -> dict:
    body = await request.json()
    _token_ok(str(body.get("token", "")), get_settings().monitor_token)
    d = _buka(str(body.get("paket", "")))
    d["pc_id"] = _identitas(d)
    d["waktu"] = int(time.time())
    d["ip"] = request.client.host if request.client else ""
    d["online"] = True
    for k in ("cpu", "ram", "disk", "gpu", "jaringan", "proses_top"):
        if not isinstance(d.get(k), str):
            d[k] = json.dumps(d.get(k), ensure_ascii=False)
    db.execute(delete(PcPulse).where(PcPulse.pc_id == d["pc_id"]))
    db.add(PcPulse(**{k: v for k, v in d.items() if hasattr(PcPulse, k)}))
    db.commit()
    return {"ok": True}


@router.get("/monitor/pcs")
def daftar_pc(token: str, db: Session = Depends(get_db)) -> dict:
    _token_ok(token, get_settings().admin_token)
    now = int(time.time())
    rows = db.scalars(select(PcPulse)).all()
    pcs = []
    for r in rows:
        pcs.append(
            {
                "pc_id": r.pc_id,
                "host": r.host,
                "user": r.user,
                "ip": r.ip,
                "waktu": r.waktu,
                "online": (now - int(r.waktu or 0)) <= ONLINE_BATAS,
                "cpu": r.cpu,
                "ram": r.ram,
                "disk": r.disk,
                "gpu": r.gpu,
                "uptime_jam": r.uptime_jam,
                "proses_top": r.proses_top,
                "jaringan": r.jaringan,
                "jam_nyala_minggu": r.jam_nyala_minggu,
                "versi_agent": r.versi_agent,
                "tugas": r.tugas,
            }
        )
    return {"pcs": pcs, "online_batas": ONLINE_BATAS}


@router.get("/monitor/pc/{pc_id}")
def detail_pc(pc_id: str, token: str, db: Session = Depends(get_db)) -> dict:
    _token_ok(token, get_settings().admin_token)
    r = db.scalar(select(PcPulse).where(PcPulse.pc_id == pc_id))
    if r is None:
        raise HTTPException(404, "pc tidak ditemukan")
    now = int(time.time())
    # scan statis terakhir bila ada (join by nama host)
    scan = db.scalar(select(ScanPerangkat).where(ScanPerangkat.nama_komputer == r.host))
    return {
        "pc_id": r.pc_id,
        "host": r.host,
        "user": r.user,
        "ip": r.ip,
        "waktu": r.waktu,
        "online": (now - int(r.waktu or 0)) <= ONLINE_BATAS,
        "cpu": r.cpu,
        "ram": r.ram,
        "disk": r.disk,
        "gpu": r.gpu,
        "uptime_jam": r.uptime_jam,
        "proses_top": r.proses_top,
        "jaringan": r.jaringan,
        "jam_nyala_minggu": r.jam_nyala_minggu,
        "versi_agent": r.versi_agent,
        "tugas": r.tugas,
        "scan": {
            f: getattr(scan, f)
            for f in ScanPerangkat.__table__.columns.keys()
            if f not in ("id", "kunci")
        }
        if scan
        else None,
    }


@router.delete("/monitor/pc/{pc_id}")
def hapus_pc(pc_id: str, token: str, db: Session = Depends(get_db)) -> dict:
    _token_ok(token, get_settings().admin_token)
    db.execute(delete(PcPulse).where(PcPulse.pc_id == pc_id))
    db.commit()
    return {"ok": True, "hapus": pc_id}


@router.get("/monitor/statistik")
def statistik(token: str, db: Session = Depends(get_db)) -> dict:
    _token_ok(token, get_settings().admin_token)
    now = int(time.time())
    total = db.scalar(select(func.count(PcPulse.pc_id))) or 0
    onl = 0
    for r in db.scalars(select(PcPulse.waktu)).all():
        if (now - int(r or 0)) <= ONLINE_BATAS:
            onl += 1
    return {"total": total, "online": onl, "offline": total - onl}


@router.post("/monitor/login")
async def login(request: Request) -> dict:
    """Tukar username+password dashboard -> ADMIN_TOKEN. Hash bcrypt disimpan di .env server."""
    import bcrypt as _bcrypt

    s = get_settings()
    body = await request.json()
    user = str(body.get("user", ""))
    pw = str(body.get("password", ""))
    if not s.admin_pw_bcrypt:
        raise HTTPException(404, "login password tidak diaktifkan")
    if not hmac.compare_digest(user.encode(), s.admin_user.encode()):
        raise HTTPException(401, "user/password salah")
    if not _bcrypt.checkpw(pw.encode(), s.admin_pw_bcrypt.encode()):
        raise HTTPException(401, "user/password salah")
    return {"token": s.admin_token}
