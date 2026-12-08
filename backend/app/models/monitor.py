"""Pulse telemetri satu PC. Satu baris per PC — pulse baru menimpa pulse lama."""
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class PcPulse(Base):
    __tablename__ = "pc_pulse"

    pc_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    waktu: Mapped[int] = mapped_column(default=0)  # epoch detik
    host: Mapped[str] = mapped_column(String(100), default="")
    user: Mapped[str] = mapped_column(String(100), default="")
    ip: Mapped[str] = mapped_column(String(45), default="")
    cpu: Mapped[str] = mapped_column(Text, default="{}")
    ram: Mapped[str] = mapped_column(Text, default="{}")
    disk: Mapped[str] = mapped_column(Text, default="{}")
    gpu: Mapped[str] = mapped_column(Text, default="{}")
    uptime_jam: Mapped[str] = mapped_column(String(10), default="")
    proses_top: Mapped[str] = mapped_column(Text, default="[]")
    jaringan: Mapped[str] = mapped_column(Text, default="{}")
    jam_nyala_minggu: Mapped[str] = mapped_column(String(10), default="")
    versi_agent: Mapped[str] = mapped_column(String(20), default="")
    tugas: Mapped[str] = mapped_column(Text, default="")
    # --- data lengkap (v2) ---
    jaringan_adapter: Mapped[str] = mapped_column(Text, default="[]")
    wifi: Mapped[str] = mapped_column(Text, default="{}")
    baterai: Mapped[str] = mapped_column(Text, default="{}")
    suhu: Mapped[str] = mapped_column(Text, default="[]")
    statik: Mapped[str] = mapped_column(Text, default="{}")
    statik_waktu: Mapped[int] = mapped_column(default=0)
