"""Tabel inti SPK: pengguna, kriteria, skala, unit, periode, penilaian, hasil WP."""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

PERAN = ("admin", "penilai", "pimpinan")


class Pengguna(Base):
    __tablename__ = "pengguna"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    nama: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(100))
    peran: Mapped[str] = mapped_column(String(20))
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)


class Kriteria(Base):
    __tablename__ = "kriteria"
    id: Mapped[int] = mapped_column(primary_key=True)
    kode: Mapped[str] = mapped_column(String(10), unique=True)
    nama: Mapped[str] = mapped_column(String(100))
    jenis: Mapped[str] = mapped_column(String(10), default="benefit")
    bobot: Mapped[float] = mapped_column(Float, default=0)
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)


class SkalaPenilaian(Base):
    __tablename__ = "skala_penilaian"
    __table_args__ = (UniqueConstraint("kriteria_id", "nilai"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    kriteria_id: Mapped[int] = mapped_column(ForeignKey("kriteria.id"), index=True)
    nilai: Mapped[int]
    deskripsi: Mapped[str] = mapped_column(String(300), default="")


class Unit(Base):
    __tablename__ = "unit"
    id: Mapped[int] = mapped_column(primary_key=True)
    kode_aset: Mapped[str] = mapped_column(String(50), unique=True)
    nama: Mapped[str] = mapped_column(String(100))
    lab: Mapped[str] = mapped_column(String(50), default="")
    merek: Mapped[str] = mapped_column(String(50), default="")
    model: Mapped[str] = mapped_column(String(100), default="")
    spesifikasi: Mapped[str] = mapped_column(String(300), default="")
    tahun_pengadaan: Mapped[int | None]
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)


class Periode(Base):
    __tablename__ = "periode"
    id: Mapped[int] = mapped_column(primary_key=True)
    nama: Mapped[str] = mapped_column(String(100), unique=True)
    mulai: Mapped[date | None] = mapped_column(Date)
    selesai: Mapped[date | None] = mapped_column(Date)
    terkunci: Mapped[bool] = mapped_column(Boolean, default=False)


class Penilaian(Base):
    __tablename__ = "penilaian"
    __table_args__ = (UniqueConstraint("periode_id", "unit_id", "kriteria_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    periode_id: Mapped[int] = mapped_column(ForeignKey("periode.id"), index=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("unit.id"), index=True)
    kriteria_id: Mapped[int] = mapped_column(ForeignKey("kriteria.id"))
    nilai: Mapped[int]
    sumber: Mapped[str] = mapped_column(String(10), default="manual")
    dinilai_oleh: Mapped[int | None] = mapped_column(ForeignKey("pengguna.id"))
    diubah: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class HasilWP(Base):
    __tablename__ = "hasil_wp"
    __table_args__ = (UniqueConstraint("periode_id", "unit_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    periode_id: Mapped[int] = mapped_column(ForeignKey("periode.id"), index=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("unit.id"))
    s: Mapped[float]
    v: Mapped[float]
    peringkat: Mapped[int]
    kelas: Mapped[str] = mapped_column(String(10))
    dihitung: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ModelPrediksi(Base):
    __tablename__ = "model_prediksi"
    id: Mapped[int] = mapped_column(primary_key=True)
    periode_id: Mapped[int] = mapped_column(ForeignKey("periode.id"))
    nama: Mapped[str] = mapped_column(String(40))
    split: Mapped[str] = mapped_column(String(10))
    random_state: Mapped[int]
    akurasi: Mapped[float]
    metrik: Mapped[str] = mapped_column(Text)  # JSON: confusion, precision, recall, f1, kriteria
    berkas: Mapped[bytes] = mapped_column(LargeBinary)  # joblib; hanya ditulis oleh server ini
    dibuat: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class LogPrediksi(Base):
    __tablename__ = "log_prediksi"
    id: Mapped[int] = mapped_column(primary_key=True)
    model_id: Mapped[int] = mapped_column(ForeignKey("model_prediksi.id"))
    pengguna_id: Mapped[int] = mapped_column(ForeignKey("pengguna.id"))
    nilai: Mapped[str] = mapped_column(String(200))
    label: Mapped[str] = mapped_column(String(10))
    waktu: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
