"""Tambah kolom yang belum ada pada tabel hasil pindai (data lama tetap). Ganti Alembic nanti."""
from sqlalchemy import Engine, inspect, text

from app.models.scan import FIELDS


def tambah_kolom_scan(engine: Engine) -> None:
    ada = {k["name"] for k in inspect(engine).get_columns("scan_perangkat")}
    with engine.begin() as con:
        for f in FIELDS:
            if f not in ada:
                con.execute(text(f"ALTER TABLE scan_perangkat ADD COLUMN {f} TEXT DEFAULT ''"))
