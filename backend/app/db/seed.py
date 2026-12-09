"""Isi awal: kriteria standar dan pembuatan pengguna.

Pakai: python -m app.db.seed kriteria
       python -m app.db.seed pengguna <username> <nama> <peran>   (kata sandi ditanyakan)
"""

import getpass
import sys

from sqlalchemy import select

from app.core.security import hash_sandi
from app.db.session import Base, SessionLocal, engine
from app.models.spk import PERAN, Kriteria, Pengguna

KRITERIA = [
    ("C1", "Tingkat Kerusakan", "benefit", 30),
    ("C2", "Dampak terhadap Praktikum", "benefit", 25),
    ("C3", "Frekuensi Penggunaan", "benefit", 25),
    ("C4", "Usia Perangkat", "benefit", 10),
    ("C5", "Estimasi Biaya Perbaikan", "cost", 10),
]


def seed_kriteria() -> int:
    with SessionLocal() as db:
        n = 0
        for kode, nama, jenis, bobot in KRITERIA:
            if not db.scalar(select(Kriteria).where(Kriteria.kode == kode)):
                db.add(Kriteria(kode=kode, nama=nama, jenis=jenis, bobot=bobot))
                n += 1
        db.commit()
        return n


def buat_pengguna(username: str, nama: str, peran: str, sandi: str) -> None:
    if peran not in PERAN:
        raise SystemExit(f"peran harus salah satu dari {PERAN}")
    with SessionLocal() as db:
        if db.scalar(select(Pengguna).where(Pengguna.username == username)):
            raise SystemExit("username sudah ada")
        db.add(Pengguna(username=username, nama=nama, peran=peran, password_hash=hash_sandi(sandi)))
        db.commit()


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    if sys.argv[1:2] == ["kriteria"]:
        print(f"{seed_kriteria()} kriteria ditambahkan")
    elif sys.argv[1:2] == ["pengguna"] and len(sys.argv) == 5:
        buat_pengguna(sys.argv[2], sys.argv[3], sys.argv[4], getpass.getpass("Kata sandi: "))
        print("pengguna dibuat")
    else:
        raise SystemExit(__doc__)
