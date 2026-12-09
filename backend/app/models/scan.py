"""Hasil pindai perangkat dari tools/scan (bahan penilaian, bukan nilai kriteria)."""
from datetime import datetime

from sqlalchemy import ForeignKey, String, Text, func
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
          "app_top_cpu", "app_top_ram", "app_sering_dipakai", "boot_30_hari", "mac", "uuid",
          "srum_status", "srum_hari_data", "srum_sejak", "srum_app_aktif", "srum_app_cpu",
          "srum_app_disk", "srum_disk_baca_gb_hari", "srum_disk_tulis_gb_hari",
          "srum_net_gb_hari", "srum_beban_cpu_indeks", "hdd_sektor_realokasi",
          "hdd_sektor_pending", "hdd_jam_nyala", "suhu_zona_c")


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
    srum_status: Mapped[str] = mapped_column(Text, default="")
    srum_hari_data: Mapped[str] = mapped_column(String(60), default="")
    srum_sejak: Mapped[str] = mapped_column(String(60), default="")
    srum_app_aktif: Mapped[str] = mapped_column(Text, default="")
    srum_app_cpu: Mapped[str] = mapped_column(Text, default="")
    srum_app_disk: Mapped[str] = mapped_column(Text, default="")
    srum_disk_baca_gb_hari: Mapped[str] = mapped_column(String(60), default="")
    srum_disk_tulis_gb_hari: Mapped[str] = mapped_column(String(60), default="")
    srum_net_gb_hari: Mapped[str] = mapped_column(String(60), default="")
    srum_beban_cpu_indeks: Mapped[str] = mapped_column(String(60), default="")
    hdd_sektor_realokasi: Mapped[str] = mapped_column(String(60), default="")
    hdd_sektor_pending: Mapped[str] = mapped_column(String(60), default="")
    hdd_jam_nyala: Mapped[str] = mapped_column(String(60), default="")
    suhu_zona_c: Mapped[str] = mapped_column(String(60), default="")


class ScanApp(Base):
    """Pemakaian 30 hari tiap aplikasi di satu komputer (dari SRUM Windows). Diganti tiap pindai."""
    __tablename__ = "scan_app"

    id: Mapped[int] = mapped_column(primary_key=True)
    perangkat_id: Mapped[int] = mapped_column(ForeignKey("scan_perangkat.id"), index=True)
    nama: Mapped[str] = mapped_column(String(200))
    jam_aktif: Mapped[float] = mapped_column(default=0)
    cpu_giga_siklus: Mapped[float] = mapped_column(default=0)
    baca_mb: Mapped[float] = mapped_column(default=0)
    tulis_mb: Mapped[float] = mapped_column(default=0)


class ScanHarian(Base):
    """Total pemakaian per hari satu komputer (CPU siklus, disk, jaringan)."""
    __tablename__ = "scan_harian"

    id: Mapped[int] = mapped_column(primary_key=True)
    perangkat_id: Mapped[int] = mapped_column(ForeignKey("scan_perangkat.id"), index=True)
    tanggal: Mapped[str] = mapped_column(String(10))
    cpu_giga_siklus: Mapped[float] = mapped_column(default=0)
    baca_mb: Mapped[float] = mapped_column(default=0)
    tulis_mb: Mapped[float] = mapped_column(default=0)
    jaringan_mb: Mapped[float] = mapped_column(default=0)


class ScanAppHarian(Base):
    """Pemakaian aplikasi per hari per komputer; menumpuk antar pindai (tanggal sama ditimpa)."""
    __tablename__ = "scan_app_harian"

    id: Mapped[int] = mapped_column(primary_key=True)
    perangkat_id: Mapped[int] = mapped_column(ForeignKey("scan_perangkat.id"), index=True)
    tanggal: Mapped[str] = mapped_column(String(10), index=True)
    nama: Mapped[str] = mapped_column(String(200))
    jam_aktif: Mapped[float] = mapped_column(default=0)
    cpu_giga_siklus: Mapped[float] = mapped_column(default=0)
    baca_mb: Mapped[float] = mapped_column(default=0)
    tulis_mb: Mapped[float] = mapped_column(default=0)


class ScanJam(Base):
    """Pemakaian per jam per komputer (zona waktu PC), menumpuk antar pindai."""
    __tablename__ = "scan_jam"

    id: Mapped[int] = mapped_column(primary_key=True)
    perangkat_id: Mapped[int] = mapped_column(ForeignKey("scan_perangkat.id"), index=True)
    jam: Mapped[str] = mapped_column(String(13), index=True)  # YYYY-MM-DD HH
    cpu_giga_siklus: Mapped[float] = mapped_column(default=0)
    baca_mb: Mapped[float] = mapped_column(default=0)
    tulis_mb: Mapped[float] = mapped_column(default=0)
    jaringan_mb: Mapped[float] = mapped_column(default=0)
    aplikasi_teratas: Mapped[str] = mapped_column(String(300), default="")
