"""Isi awal: kriteria standar dan pembuatan pengguna.

Pakai: python -m app.db.seed kriteria
       python -m app.db.seed pengguna <username> <nama> <peran>   (kata sandi ditanyakan)
"""

import getpass
import sys

from sqlalchemy import select

from app.core.security import hash_sandi
from app.db.session import Base, SessionLocal, engine
from app.models.spk import PERAN, Kriteria, Pengguna, SkalaPenilaian

KRITERIA = [
    ("C1", "Tingkat Kerusakan", "benefit", 30),
    ("C2", "Dampak terhadap Praktikum", "benefit", 25),
    ("C3", "Frekuensi Penggunaan", "benefit", 25),
    ("C4", "Usia Perangkat", "benefit", 10),
    ("C5", "Estimasi Biaya Perbaikan", "cost", 10),
]

SKALA = {
    "C1": [
        "Sangat ringan: seluruh fungsi normal, hanya perlu pembersihan",
        "Ringan: sebagian kecil fungsi terganggu",
        "Sedang: beberapa fungsi tidak normal",
        "Berat: sebagian besar fungsi tidak dapat dipakai",
        "Sangat berat: unit tidak dapat dipakai",
    ],
    "C2": [
        "Tidak berpengaruh pada praktikum",
        "Ada unit cadangan sehingga praktikum tetap normal",
        "Mahasiswa harus berbagi unit",
        "Sebagian besar kegiatan praktikum pada unit itu tidak dapat dilakukan",
        "Praktikum tidak dapat dilaksanakan pada unit itu",
    ],
    "C3": [
        "Kurang dari 2 jam per minggu",
        "2 sampai 5 jam per minggu",
        "6 sampai 10 jam per minggu",
        "11 sampai 20 jam per minggu",
        "Lebih dari 20 jam per minggu",
    ],
    "C4": [
        "Sampai 1 tahun",
        "2 sampai 3 tahun",
        "4 sampai 5 tahun",
        "6 sampai 7 tahun",
        "Lebih dari 7 tahun",
    ],
    "C5": [
        "Sampai Rp100.000",
        "Rp100.001 sampai Rp300.000",
        "Rp300.001 sampai Rp750.000",
        "Rp750.001 sampai Rp1.500.000",
        "Di atas Rp1.500.000",
    ],
}


def seed_kriteria() -> int:
    with SessionLocal() as db:
        n = 0
        for kode, nama, jenis, bobot in KRITERIA:
            if not db.scalar(select(Kriteria).where(Kriteria.kode == kode)):
                db.add(Kriteria(kode=kode, nama=nama, jenis=jenis, bobot=bobot))
                n += 1
        db.commit()
        for k in db.scalars(select(Kriteria)).all():
            ada = db.scalar(select(SkalaPenilaian).where(SkalaPenilaian.kriteria_id == k.id))
            if not ada:
                db.add_all(
                    SkalaPenilaian(kriteria_id=k.id, nilai=i, deskripsi=t)
                    for i, t in enumerate(SKALA.get(k.kode, []), 1)
                )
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
