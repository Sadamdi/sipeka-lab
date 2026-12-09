"""Hasil pindai perangkat dari tools/scan (bahan penilaian, bukan nilai kriteria)."""
from datetime import datetime

from sqlalchemy import String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

FIELDS = ("lab", "nama_komputer", "merek", "model", "nomor_seri", "cpu", "ram_gb", "disk",
          "sisa_c_gb", "os", "tanggal_bios", "jaringan", "monitor", "keyboard", "mouse",
          "perangkat_error", "uptime_jam", "crash_30_hari",
          "jam_nyala_minggu",
          "disk_smart",
          "ssd_sehat_persen",
          "disk_jam_nyala",
          "disk_suhu_c",
          "disk_tulis_tb",
          "disk_error_media",
          "baterai_sehat_persen",
          "baterai_siklus",
          "bsod_30_hari",
          "whea_30_hari",
          "disk_event_30_hari",
          "ram_modul",
          "gpu",
          "volume",
          "inti_cpu",
          "hak_admin", "app_crash_30_hari", "os_install",
          "beban_cpu_rata", "beban_cpu_maks", "beban_ram_persen", "beban_disk_persen",
          "beban_gpu_persen",
          "app_top_cpu", "app_top_ram", "app_sering_dipakai", "boot_30_hari", "mac", "uuid")


class ScanPerangkat(Base):
    __tablename__ = "scan_perangkat"

    id: Mapped[int] = mapped_column(primary_key=True)
    kunci: Mapped[str] = mapped_column(String(200), unique=True)
    waktu: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    lab: Mapped[str] = mapped_column(String(100), default="")
    nama_komputer: Mapped[str] = mapped_column(String(100), default="")
    merek: Mapped[str] = mapped_column(String(100), default="")
    model: Mapped[str] = mapped_column(String(100), default="")
    nomor_seri: Mapped[str] = mapped_column(String(100), default="")
    cpu: Mapped[str] = mapped_column(String(150), default="")
    ram_gb: Mapped[str] = mapped_column(String(10), default="")
    disk: Mapped[str] = mapped_column(Text, default="")
    sisa_c_gb: Mapped[str] = mapped_column(String(10), default="")
    os: Mapped[str] = mapped_column(String(150), default="")
    tanggal_bios: Mapped[str] = mapped_column(String(20), default="")
    jaringan: Mapped[str] = mapped_column(String(10), default="")
    monitor: Mapped[str] = mapped_column(String(10), default="")
    keyboard: Mapped[str] = mapped_column(String(10), default="")
    mouse: Mapped[str] = mapped_column(String(10), default="")
    perangkat_error: Mapped[str] = mapped_column(Text, default="")
    uptime_jam: Mapped[str] = mapped_column(String(10), default="")
    crash_30_hari: Mapped[str] = mapped_column(String(10), default="")
    jam_nyala_minggu: Mapped[str] = mapped_column(String(10), default="")
    disk_smart: Mapped[str] = mapped_column(Text, default="")
    ssd_sehat_persen: Mapped[str] = mapped_column(String(20), default="")
    disk_jam_nyala: Mapped[str] = mapped_column(String(20), default="")
    disk_suhu_c: Mapped[str] = mapped_column(String(20), default="")
    disk_tulis_tb: Mapped[str] = mapped_column(String(20), default="")
    disk_error_media: Mapped[str] = mapped_column(String(20), default="")
    baterai_sehat_persen: Mapped[str] = mapped_column(String(20), default="")
    baterai_siklus: Mapped[str] = mapped_column(String(20), default="")
    bsod_30_hari: Mapped[str] = mapped_column(String(20), default="")
    whea_30_hari: Mapped[str] = mapped_column(String(20), default="")
    disk_event_30_hari: Mapped[str] = mapped_column(String(20), default="")
    ram_modul: Mapped[str] = mapped_column(Text, default="")
    gpu: Mapped[str] = mapped_column(Text, default="")
    volume: Mapped[str] = mapped_column(Text, default="")
    inti_cpu: Mapped[str] = mapped_column(String(20), default="")
    hak_admin: Mapped[str] = mapped_column(String(20), default="")
    app_crash_30_hari: Mapped[str] = mapped_column(String(20), default="")
    os_install: Mapped[str] = mapped_column(String(20), default="")
    beban_cpu_rata: Mapped[str] = mapped_column(String(60), default="")
    beban_cpu_maks: Mapped[str] = mapped_column(String(60), default="")
    beban_ram_persen: Mapped[str] = mapped_column(String(60), default="")
    beban_disk_persen: Mapped[str] = mapped_column(String(60), default="")
    beban_gpu_persen: Mapped[str] = mapped_column(String(60), default="")
    boot_30_hari: Mapped[str] = mapped_column(String(60), default="")
    mac: Mapped[str] = mapped_column(String(60), default="")
    uuid: Mapped[str] = mapped_column(String(60), default="")
    app_top_cpu: Mapped[str] = mapped_column(Text, default="")
    app_top_ram: Mapped[str] = mapped_column(Text, default="")
    app_sering_dipakai: Mapped[str] = mapped_column(Text, default="")
