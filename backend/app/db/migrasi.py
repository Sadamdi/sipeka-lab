"""Tambah kolom yang belum ada pada tabel (data lama tetap). Ganti Alembic nanti."""
from sqlalchemy import Engine, inspect, text

from app.models.monitor import PcPulse
from app.models.riwayat import RiwayatPc
from app.models.scan import FIELDS


def _tambah_kolom(engine: Engine, tabel: str, model, lewati: set[str]) -> None:
    """Tambah kolom model yang belum ada di tabel. Tipe diambil dari model."""
    if tabel not in inspect(engine).get_table_names():
        return
    ada = {k["name"] for k in inspect(engine).get_columns(tabel)}
    with engine.begin() as con:
        for kol in model.__table__.columns:
            nama = kol.name
            if nama in ada or nama in lewati:
                continue
            tipe = kol.type.compile(engine.dialect)
            default = "''" if "CHAR" in tipe.upper() or "TEXT" in tipe.upper() else "0"
            con.execute(text(f"ALTER TABLE {tabel} ADD COLUMN {nama} {tipe} DEFAULT {default}"))


def tambah_kolom_scan(engine: Engine) -> None:
    ada = {k["name"] for k in inspect(engine).get_columns("scan_perangkat")}
    with engine.begin() as con:
        for f in FIELDS:
            if f not in ada:
                con.execute(text(f"ALTER TABLE scan_perangkat ADD COLUMN {f} TEXT DEFAULT ''"))


def tambah_kolom_monitor(engine: Engine) -> None:
    """Kolom telemetri baru (v2): adapter jaringan, wifi, baterai, suhu, data statik."""
    _tambah_kolom(engine, "pc_pulse", PcPulse, {"pc_id"})
    _tambah_kolom(engine, "riwayat_pc", RiwayatPc, {"id", "pc_id", "waktu"})
