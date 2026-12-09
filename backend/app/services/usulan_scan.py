"""Usulan awal dari data pindai, dengan aturan tetap. Laboran yang memutuskan nilai akhir.

C2 (dampak praktikum) tidak bisa diukur dari komputer. C5 hanya perkiraan kasar dari
harga pasar komponen; teknisi yang memastikan.
"""
import json
import re
from pathlib import Path

KOLOM = ("tahun_perkiraan", "gejala_terdeteksi", "usul_c1", "usul_c3", "usul_c4",
         "biaya_estimasi_rp", "usul_c5", "dasar_biaya", "rata_jam_per_hari_seumur")

_BERKAS = Path(__file__).resolve().parents[1] / "data" / "harga_pasar.json"
HARGA = json.loads(_BERKAS.read_text(encoding="utf-8"))["komponen"]
ABAIKAN_PERANGKAT = ("System Firmware", "Personal Area Network")  # bawaan/virtual Windows


def _angka(v: str) -> float | None:
    try:
        return float(v)
    except ValueError:
        return None


def usulan(d: dict[str, str], tahun_pindai: int) -> list[object]:
    gejala: list[str] = []
    tingkat = 1
    disk = d.get("disk", "").lower()
    if any(k in disk for k in ("unhealthy", "warning", "pred fail", "error")) \
            or "akan gagal" in d.get("disk_smart", ""):
        gejala.append("disk bermasalah")
        tingkat = 4
    rusak = [x.strip() for x in d.get("perangkat_error", "").split(";")
             if x.strip() and not any(a in x for a in ABAIKAN_PERANGKAT)]
    if rusak:
        gejala.append("perangkat error: " + "; ".join(rusak))
        tingkat = max(tingkat, 3)
    paksa = max([int(m) for m in re.findall(r"mati paksa (\d+)", d.get("disk_smart", ""))] or [0])
    if paksa >= 200:
        gejala.append(f"SSD mati paksa {paksa} kali (listrik sering diputus/tombol power)")
        tingkat = max(tingkat, 3)
    crash = _angka(d.get("crash_30_hari", "")) or 0
    if crash:
        gejala.append(f"mati mendadak {crash:.0f} kali dalam 30 hari")
        tingkat = max(tingkat, 3 if crash >= 3 else 2)
    sisa = _angka(d.get("sisa_c_gb", ""))
    if sisa is not None and sisa < 10:
        gejala.append("drive C hampir penuh")
        tingkat = max(tingkat, 2)
    if d.get("jaringan") == "tidak":
        gejala.append("jaringan tidak tersambung")
        tingkat = max(tingkat, 2)

    sehat = _angka(d.get("ssd_sehat_persen", ""))
    if sehat is not None and sehat < 80:
        gejala.append(f"kesehatan SSD {sehat:.0f}%")
        tingkat = max(tingkat, 4 if sehat < 50 else 2)
    for kunci, teks, nilai in (("disk_error_media", "error media disk", 4),
                               ("disk_event_30_hari", "error disk di log", 3),
                               ("whea_30_hari", "error hardware (WHEA)", 3),
                               ("bsod_30_hari", "layar biru", 3),
                               ("app_crash_30_hari", "aplikasi crash", 2)):
        jumlah = _angka(d.get(kunci, "")) or 0
        if jumlah:
            gejala.append(f"{teks}: {jumlah:.0f}")
            tingkat = max(tingkat, nilai)
    baterai = _angka(d.get("baterai_sehat_persen", ""))
    if baterai is not None and baterai < 60:
        gejala.append(f"baterai tinggal {baterai:.0f}%")
        tingkat = max(tingkat, 2)

    jam = _angka(d.get("jam_nyala_minggu", ""))
    c3 = "" if jam is None else 1 if jam < 2 else 2 if jam <= 5 else 3 if jam <= 10 else \
        4 if jam <= 20 else 5

    teks = d.get("tanggal_bios", "")[:4]
    tahun = int(teks) if teks.isdigit() else None
    c4: object = ""
    if tahun:
        usia = tahun_pindai - tahun
        c4 = 1 if usia <= 1 else 2 if usia <= 3 else 3 if usia <= 5 else 4 if usia <= 7 else 5

    biaya, dasar = _biaya(d, sehat)
    c5 = 1 if biaya <= 100_000 else 2 if biaya <= 300_000 else 3 if biaya <= 750_000 else \
        4 if biaya <= 1_500_000 else 5
    jam_disk = _angka(d.get("disk_jam_nyala", ""))
    seumur = ""
    if tahun and jam_disk is not None:
        hari = max((tahun_pindai - tahun) * 365, 1)
        seumur = round(jam_disk / hari, 1)
    return [tahun or "", "; ".join(gejala) or "tidak terdeteksi", tingkat, c3, c4,
            biaya, c5, dasar, seumur]


def _biaya(d: dict[str, str], sehat: float | None) -> tuple[int, str]:
    """Jumlah harga komponen yang kemungkinan diganti. Tanpa gejala: biaya pemeliharaan (0)."""
    total, dasar = 0, []
    disk_bermasalah = (
        (sehat is not None and sehat < 50)
        or (_angka(d.get("disk_error_media", "")) or 0)
        or (_angka(d.get("disk_event_30_hari", "")) or 0)
        or "akan gagal" in d.get("disk_smart", ""))
    if disk_bermasalah:
        total += HARGA["ssd_256_nvme"]["rp"]
        dasar.append(f"ganti SSD 256GB ~Rp{HARGA['ssd_256_nvme']['rp']:,}".replace(",", "."))
        jasa = HARGA["jasa_ganti_disk"]["rp"] + HARGA["jasa_install_ulang_os"]["rp"]
        total += jasa
        dasar.append(f"jasa pasang disk + install ulang ~Rp{jasa:,}".replace(",", "."))
    if not dasar:
        return 0, "tidak ada komponen yang terdeteksi perlu diganti (jasa dihitung hanya bila ada)"
    return total, "; ".join(dasar) + " (harga pasar, perlu konfirmasi teknisi)"
