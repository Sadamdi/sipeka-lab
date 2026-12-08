"""Riwayat pulse per PC — untuk grafik live di dashboard (dibersihkan otomatis)."""
from sqlalchemy import Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class RiwayatPc(Base):
    __tablename__ = "riwayat_pc"

    id: Mapped[int] = mapped_column(primary_key=True)
    pc_id: Mapped[str] = mapped_column(String(120))
    waktu: Mapped[int] = mapped_column(Integer)  # epoch detik
    cpu_beban: Mapped[str] = mapped_column(String(10), default="")
    ram_pakai: Mapped[str] = mapped_column(String(10), default="")
    disk_c_bebas: Mapped[str] = mapped_column(String(10), default="")
    catatan: Mapped[str] = mapped_column(Text, default="")
    # metrik tambahan untuk grafik (v2)
    cpu_suhu: Mapped[str] = mapped_column(String(10), default="")
    cpu_daya_w: Mapped[str] = mapped_column(String(10), default="")
    net_rx_bps: Mapped[str] = mapped_column(String(20), default="")
    net_tx_bps: Mapped[str] = mapped_column(String(20), default="")
    disk_baca_bps: Mapped[str] = mapped_column(String(20), default="")
    disk_tulis_bps: Mapped[str] = mapped_column(String(20), default="")


Index("ix_riwayat_pc_pc_waktu", RiwayatPc.pc_id, RiwayatPc.waktu)
