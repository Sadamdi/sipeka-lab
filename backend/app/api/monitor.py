"""Ingest telemetri live dari agent-monitor tiap PC (token tulis) dan data untuk dashboard admin.

Agent mengirim JSON terenkripsi (AES-256-CBC+HMAC, kunci dari MONITOR_TOKEN via PBKDF2).
Token dibutuhkan di body; tanpa token yang benar semua endpoint menolak.
Riwayat pulse disimpan untuk grafik live; dibersihkan otomatis (retensi 2 jam).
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
from app.models.riwayat import RiwayatPc
from app.models.scan import ScanPerangkat

router = APIRouter(tags=["monitor"])

ONLINE_BATAS = 45  # detik tanpa pulse -> dianggap offline
RIWAYAT_RETENSI = 7200  # detik (2 jam) riwayat dipertahankan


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
    for k in ("cpu", "ram", "disk", "gpu", "jaringan", "proses_top",
              "jaringan_adapter", "wifi", "baterai", "suhu"):
        if not isinstance(d.get(k), str):
            d[k] = json.dumps(d.get(k), ensure_ascii=False)
    statik = d.pop("statik", None)
    lama = db.scalar(select(PcPulse).where(PcPulse.pc_id == d["pc_id"]))
    if statik and not isinstance(statik, str):
        d["statik"] = json.dumps(statik, ensure_ascii=False)
        d["statik_waktu"] = d["waktu"]
    elif lama is not None:
        # pulse tanpa data statik: pertahankan statik yang sudah ada
        d["statik"] = lama.statik
        d["statik_waktu"] = lama.statik_waktu
    db.execute(delete(PcPulse).where(PcPulse.pc_id == d["pc_id"]))
    db.add(PcPulse(**{k: v for k, v in d.items() if hasattr(PcPulse, k)}))
    # riwayat ringkas untuk grafik live (CPU/RAM/disk C)
    cpu_beban = ""
    try:
        cpu_obj = json.loads(d["cpu"])
        cpu_beban = str(cpu_obj.get("beban", ""))
    except Exception:
        pass
    ram_pakai = ""
    try:
        ram_obj = json.loads(d["ram"])
        tot, bebas = float(ram_obj.get("total_gb", 0) or 0), float(ram_obj.get("bebas_gb", 0) or 0)
        ram_pakai = str(round((tot - bebas) / tot * 100, 1)) if tot else ""
    except Exception:
        pass
    disk_c = ""
    try:
        disk_obj = json.loads(d["disk"])
        disk_c = str(disk_obj.get("C", {}).get("bebas_gb", ""))
    except Exception:
        pass
    cpu_suhu = cpu_daya = ""
    try:
        o = json.loads(d["cpu"])
        cpu_suhu = "" if o.get("suhu_c") is None else str(o.get("suhu_c"))
        cpu_daya = "" if o.get("daya_w") is None else str(o.get("daya_w"))
    except Exception:
        pass
    net_rx = net_tx = ""
    try:
        ad = json.loads(d["jaringan_adapter"])
        rx = sum(float(a.get("rx_bps") or 0) for a in ad)
        tx = sum(float(a.get("tx_bps") or 0) for a in ad)
        net_rx, net_tx = str(round(rx)), str(round(tx))
    except Exception:
        pass
    d_baca = d_tulis = ""
    try:
        fk = json.loads(d["disk"]).get("fisik") or []
        d_baca = str(round(sum(float(f.get("baca_bps") or 0) for f in fk)))
        d_tulis = str(round(sum(float(f.get("tulis_bps") or 0) for f in fk)))
    except Exception:
        pass
    db.add(RiwayatPc(pc_id=d["pc_id"], waktu=d["waktu"], cpu_beban=cpu_beban,
                     ram_pakai=ram_pakai, disk_c_bebas=disk_c,
                     cpu_suhu=cpu_suhu, cpu_daya_w=cpu_daya,
                     net_rx_bps=net_rx, net_tx_bps=net_tx,
                     disk_baca_bps=d_baca, disk_tulis_bps=d_tulis))
    # buang riwayat lebih tua dari retensi
    db.execute(delete(RiwayatPc).where(RiwayatPc.waktu < d["waktu"] - RIWAYAT_RETENSI))
    db.commit()
    return {"ok": True}


@router.get("/monitor/riwayat/{pc_id}")
def riwayat_pc(pc_id: str, token: str, db: Session = Depends(get_db)) -> dict:
    """Deret waktu (waktu, cpu, ram, disk_c) untuk grafik live — maksimal 2 jam."""
    _token_ok(token, get_settings().admin_token)
    rows = db.scalars(
        select(RiwayatPc).where(RiwayatPc.pc_id == pc_id).order_by(RiwayatPc.waktu)
    ).all()
    return {
        "pc_id": pc_id,
        "titik": [
            {
                "t": r.waktu,
                "cpu": r.cpu_beban,
                "ram": r.ram_pakai,
                "disk": r.disk_c_bebas,
                "suhu": r.cpu_suhu,
                "daya": r.cpu_daya_w,
                "rx": r.net_rx_bps,
                "tx": r.net_tx_bps,
                "disk_r": r.disk_baca_bps,
                "disk_w": r.disk_tulis_bps,
            }
            for r in rows
        ],
    }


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
                "jaringan_adapter": r.jaringan_adapter,
                "wifi": r.wifi,
                "baterai": r.baterai,
                "suhu": r.suhu,
                "statik": r.statik,
                "statik_waktu": r.statik_waktu,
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
        "jaringan_adapter": r.jaringan_adapter,
        "wifi": r.wifi,
        "baterai": r.baterai,
        "suhu": r.suhu,
        "statik": r.statik,
        "statik_waktu": r.statik_waktu,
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
    db.execute(delete(RiwayatPc).where(RiwayatPc.pc_id == pc_id))
    db.commit()
    return {"ok": True, "hapus": pc_id}


@router.post("/monitor/purge")
async def purge_pc(request: Request, db: Session = Depends(get_db)) -> dict:
    """Purge total satu PC: dipanggil AGENT_REMOVER di PC terkait (token monitor).

    Body: {token, machine_id} — menghapus pulse + seluruh riwayat PC itu.
    """
    body = await request.json()
    _token_ok(str(body.get("token", "")), get_settings().monitor_token)
    pc_id = str(body.get("machine_id", ""))[:120]
    if not pc_id:
        raise HTTPException(400, "machine_id wajib")
    db.execute(delete(PcPulse).where(PcPulse.pc_id == pc_id))
    db.execute(delete(RiwayatPc).where(RiwayatPc.pc_id == pc_id))
    db.commit()
    return {"ok": True, "purge": pc_id}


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
