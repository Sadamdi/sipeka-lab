"""Unduh hasil pindai dan buat Excel rapi + dashboard. Berkas baru tiap kali, isian lama aman.

Pakai: python tools/scan/ambil_data.py <folder_UAS>
Isi: Dashboard, Ringkasan PC, Data Unit (formulir), Top Aplikasi, Riwayat Harian, Hasil Pindai Lengkap.
"""
import csv
import getpass
import io
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
DASAR = os.environ.get("SIPEKA_URL", "https://sipeka-lab.vercel.app")
GELAP, AKSEN, MUDA, ABU = "1F3A5F", "2F80ED", "EAF2FF", "F5F7FA"
TIPIS = Border(*[Side(style="thin", color="D0D7E2")] * 4)


def minta_sandi() -> str:
    """Tanya sandi unduh data (tidak ditampilkan saat diketik). Sandi diperiksa server."""
    for sisa in (3, 2, 1):
        sandi = getpass.getpass("Masukkan sandi unduh data SiPeKa Lab: ").strip()
        req = urllib.request.Request(f"{DASAR}/api/scan.csv", headers={"User-Agent": "sipeka-lab", "X-Sandi-Data": sandi})
        try:
            urllib.request.urlopen(req, timeout=120).close()
            return sandi
        except urllib.error.HTTPError as e:
            if e.code != 401:
                raise
            print(f"Sandi salah. Sisa percobaan: {sisa - 1}")
    sys.exit("Gagal: sandi salah 3 kali. Data tidak diunduh.")


SANDI = minta_sandi()


TOTAL_TAHAP = 15


class Progres:
    """Satu baris yang diperbarui terus: lama berjalan, tahap ke berapa, dan kegiatan sekarang."""

    def __init__(self) -> None:
        self.mulai = time.time()
        self.tahap_ke = 0
        self.teks = ""
        self.hidup = False

    def _loop(self) -> None:
        while self.hidup:
            self._tulis()
            time.sleep(0.5)

    def _tulis(self) -> None:
        d = int(time.time() - self.mulai)
        isi = f"[{d // 60:02d}:{d % 60:02d}] Tahap {self.tahap_ke}/{TOTAL_TAHAP}: {self.teks}"
        sys.stdout.write("\r" + isi.ljust(86))
        sys.stdout.flush()

    def tahap(self, teks: str) -> None:
        self.tahap_ke += 1
        self.teks = teks
        if not self.hidup:
            self.hidup = True
            threading.Thread(target=self._loop, daemon=True).start()

    def selesai(self) -> None:
        if self.hidup:
            self.hidup = False
            time.sleep(0.6)
            self.teks = "selesai"
            self.tahap_ke = TOTAL_TAHAP
            self._tulis()
            sys.stdout.write("\n")
            sys.stdout.flush()


progres = Progres()


def ambil(jalur: str) -> list[dict[str, str]]:
    progres.tahap(f"mengunduh {jalur} dari server")
    req = urllib.request.Request(f"{DASAR}/api/{jalur}", headers={"User-Agent": "sipeka-lab", "X-Sandi-Data": SANDI})
    with urllib.request.urlopen(req, timeout=120) as r:
        return list(csv.DictReader(io.StringIO(r.read().decode("utf-8"))))


def angka(v: str) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def judul(ws, teks: str, sub: str, lebar: int) -> None:
    ws.sheet_view.showGridLines = False
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=lebar)
    ws.cell(1, 1, teks).font = Font(name="Calibri", size=18, bold=True, color="FFFFFF")
    ws.cell(1, 1).fill = PatternFill("solid", fgColor=GELAP)
    ws.cell(1, 1).alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 34
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=lebar)
    ws.cell(2, 1, sub).font = Font(name="Calibri", size=10, italic=True, color="5A6B85")
    ws.cell(2, 1).alignment = Alignment(indent=1)


def tabel(ws, baris0: int, kepala: list[str], isi: list[list[object]], lebar: list[int]) -> int:
    for k, h in enumerate(kepala, 1):
        c = ws.cell(baris0, k, h)
        c.font = Font(name="Calibri", bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=AKSEN)
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        c.border = TIPIS
    ws.row_dimensions[baris0].height = 32
    for i, r in enumerate(isi, 1):
        for k, v in enumerate(r, 1):
            c = ws.cell(baris0 + i, k, v)
            c.border = TIPIS
            c.font = Font(name="Calibri", size=10)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if i % 2 == 0:
                c.fill = PatternFill("solid", fgColor=ABU)
    for k, w in enumerate(lebar, 1):
        ws.column_dimensions[get_column_letter(k)].width = w
    return baris0 + len(isi)


def kartu(ws, kolom: int, label: str, nilai: object) -> None:
    ws.merge_cells(start_row=4, start_column=kolom, end_row=4, end_column=kolom + 1)
    ws.merge_cells(start_row=5, start_column=kolom, end_row=5, end_column=kolom + 1)
    a, b = ws.cell(4, kolom, label), ws.cell(5, kolom, nilai)
    a.font = Font(name="Calibri", size=10, color="5A6B85", bold=True)
    b.font = Font(name="Calibri", size=22, bold=True, color=GELAP)
    isian = PatternFill("solid", fgColor=MUDA)
    for c in (a, b, ws.cell(4, kolom + 1), ws.cell(5, kolom + 1)):
        c.fill = isian
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[5].height = 38


KATA_PRAKTIKUM = ("xampp", "mysql", "safeexam", "studio", "code.exe", "python", "node", "netbeans",
                  "eclipse", "packettracer", "wireshark", "virtualbox", "vmware", "android",
                  "pycharm", "intellij", "arduino", "matlab", "autocad", "blender", "unity")


def bukti_praktikum(apps: str) -> str:
    """Aplikasi praktikum/ujian yang terdeteksi sering dipakai (bukti, bukan nilai C2)."""
    ketemu = [a.split(" ")[0] for a in apps.split(";") if any(k in a.lower() for k in KATA_PRAKTIKUM)]
    return ", ".join(ketemu[:5]) or "tidak terdeteksi"


def perlu_perhatian(d: dict[str, str]) -> bool:
    return d["gejala_terdeteksi"] not in ("", "tidak terdeteksi") or (angka(d["usul_c1"]) or 0) >= 3


JADWAL = "'Jadwal Praktikum'"


def c2_dari_pemakaian(pc: str) -> tuple[int | str, str]:
    """Usulan C2 dari riwayat harian: porsi hari yang memakai aplikasi praktikum/ujian >= 0,5 jam."""
    per_hari: dict[str, float] = {}
    semua = set()
    for h in hari_app:
        if h["nama_komputer"] != pc:
            continue
        semua.add(h["tanggal"])
        if any(k in h["aplikasi"].lower() for k in KATA_PRAKTIKUM):
            per_hari[h["tanggal"]] = per_hari.get(h["tanggal"], 0) + (angka(h["jam_aktif"]) or 0)
    if not semua:
        return "", "belum ada riwayat aplikasi per hari"
    aktif = sum(1 for v in per_hari.values() if v >= 0.5)
    porsi = aktif / len(semua)
    nilai = 1 if aktif == 0 else 2 if porsi < 0.2 else 3 if porsi < 0.4 else 4 if porsi < 0.6 else 5
    return nilai, f"app praktikum dipakai {aktif} dari {len(semua)} hari ({porsi:.0%})"


def rumus_c2(r: int) -> str:
    """Usulan C2 dari Jadwal Praktikum: rasio mahasiswa terbesar / jumlah PC lab. Kosong bila belum diisi."""
    mhs = f"_xlfn.MAXIFS({JADWAL}!$E$5:$E$54,{JADWAL}!$A$5:$A$54,C{r})"
    pc = f"_xlfn.MAXIFS({JADWAL}!$F$5:$F$54,{JADWAL}!$A$5:$A$54,C{r})"
    return (f'=IF(OR({mhs}=0,{pc}=0),"",IF({mhs}/{pc}<=0.8,2,IF({mhs}/{pc}<=1,3,'
            f'IF({mhs}/{pc}<=1.3,4,5))))')


def rumus_c2_gabung(r: int, cadangan: object) -> str:
    """Jadwal Praktikum dipakai bila terisi; bila tidak, usulan dari pemakaian harian."""
    jadwal = rumus_c2(r)[1:]
    return f'=IF({jadwal}<>"",{jadwal},{cadangan if cadangan != "" else chr(34) * 2})'


data = ambil("scan.csv")
if not data:
    progres.selesai()
    sys.exit("Database masih kosong: belum ada komputer yang dipindai.")
apl, harian = ambil("scan_app.csv"), ambil("scan_harian.csv")
hari_app = ambil("scan_app_harian.csv")
jam = ambil("scan_jam.csv")
_dobel = {n for n in (d["nama_komputer"] for d in data) if sum(
    x["nama_komputer"] == n for x in data) > 1}
LABEL = {d["id_perangkat"]: (f"{d['nama_komputer']} (SN {d['nomor_seri'][-4:]})"
                             if d["nama_komputer"] in _dobel else d["nama_komputer"]) for d in data}
for _daftar in (data, apl, harian, hari_app, jam):
    for _x in _daftar:
        _x["nama_komputer"] = LABEL.get(_x["id_perangkat"], _x["nama_komputer"])

uas = Path(sys.argv[1])
wb = load_workbook(uas / "Form_Pengumpulan_Data_Lab.xlsx")
ws = wb["Data Unit"]
for i, d in enumerate(data, 1):
    spek = f"{d['cpu']}, RAM {d['ram_gb']} GB, {d['disk']}"
    isi = [i, d["nama_komputer"], d["lab"], f"{d['merek']} {d['model']}", spek,
           d["tahun_perkiraan"], d["gejala_terdeteksi"], d["usul_c1"], "=C2FORMULA", d["usul_c3"],
           d["usul_c4"], d["usul_c5"], "Usulan pindai (konfirmasi laboran)", d["waktu_utc"][:10]]
    for k, v in enumerate(isi, 1):
        if isinstance(v, str) and v.isdigit():
            v = int(v)
        if v == "=C2FORMULA":
            v = rumus_c2_gabung(i + 1, c2_dari_pemakaian(d["nama_komputer"])[0])
        c = ws.cell(i + 1, k, v)
        c.border = Border(*[Side(style="thin")] * 4)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        c.font = Font(name="Times New Roman")

jp = wb.create_sheet("Jadwal Praktikum", 1)
judul(jp, "Jadwal Praktikum per Lab (isi laboran/asisten)",
      "Dipakai untuk usulan C2 Dampak praktikum di Data Unit. Rasio = mahasiswa / jumlah PC lab: "
      "<=0,8 -> 2 (ada cadangan), <=1 -> 3 (berbagi unit), <=1,3 -> 4, >1,3 -> 5.", 6)
tabel(jp, 4, ["Lab (sama persis dgn kolom Lab)", "Mata kuliah / praktikum", "Hari", "Jam",
              "Jumlah mahasiswa", "Jumlah PC di lab"], [[None] * 6 for _ in range(50)],
      [30, 34, 12, 14, 16, 16])
jp.cell(5, 1, data[0]["lab"])

merah = PatternFill("solid", bgColor="F8B4B4")
kuning = PatternFill("solid", bgColor="FDE9A9")

progres.tahap("menyusun lembar Ringkasan PC")
# ---- Ringkasan PC ----
rs = wb.create_sheet("Ringkasan PC", 0)
judul(rs, "Ringkasan Kondisi PC Laboratorium", f"Dibuat {datetime.now():%d %b %Y %H:%M} dari "
      f"{len(data)} pindai. Nilai C1/C3/C4 = usulan, perlu konfirmasi teknisi.", 17)
kepala = ["No", "Komputer", "Lab", "Model", "Tahun", "SSD sehat %", "Suhu disk °C", "Sisa C GB",
          "Beban CPU %", "RAM terpakai %", "Baca disk GB/hari", "Tulis disk GB/hari",
          "Mati paksa/crash", "Gejala terdeteksi", "C1", "C3", "C4", "Bukti pemakaian praktikum",
          "Dasar usulan C2"]
isi = []
for i, d in enumerate(data, 1):
    isi.append([i, d["nama_komputer"], d["lab"], f"{d['merek']} {d['model']}",
                angka(d["tahun_perkiraan"]), angka(d["ssd_sehat_persen"]), angka(d["disk_suhu_c"]),
                angka(d["sisa_c_gb"]), angka(d["beban_cpu_rata"]), angka(d["beban_ram_persen"]),
                angka(d["srum_disk_baca_gb_hari"]), angka(d["srum_disk_tulis_gb_hari"]),
                f"{d['crash_30_hari'] or 0} crash / {d['bsod_30_hari'] or 0} BSOD",
                d["gejala_terdeteksi"], angka(d["usul_c1"]), angka(d["usul_c3"]),
                angka(d["usul_c4"]), bukti_praktikum(d["app_sering_dipakai"]), c2_dari_pemakaian(d["nama_komputer"])[1]])
akhir = tabel(rs, 4, kepala, isi,
              [5, 16, 10, 28, 8, 10, 10, 10, 10, 11, 12, 12, 16, 44, 6, 6, 6, 40, 36])
rs.freeze_panes = "C5"
rs.auto_filter.ref = f"A4:{get_column_letter(len(kepala))}{akhir}"
cf = rs.conditional_formatting
cf.add(f"F5:F{akhir}", CellIsRule(operator="lessThan", formula=["50"], fill=merah))
cf.add(f"F5:F{akhir}", CellIsRule(operator="between", formula=["50", "79"], fill=kuning))
cf.add(f"G5:G{akhir}", CellIsRule(operator="greaterThan", formula=["60"], fill=merah))
cf.add(f"H5:H{akhir}", CellIsRule(operator="lessThan", formula=["20"], fill=merah))
for kol in ("O", "P", "Q"):
    cf.add(f"{kol}5:{kol}{akhir}", CellIsRule(operator="greaterThanOrEqual", formula=["4"], fill=merah))
    cf.add(f"{kol}5:{kol}{akhir}", CellIsRule(operator="equal", formula=["3"], fill=kuning))
cf.add(f"I5:I{akhir}", DataBarRule(start_type="num", start_value=0, end_type="num",
                                   end_value=100, color=AKSEN))

# ---- Penyaring proses sistem (sama dengan script pindai) ----
SISTEM = re.compile(r"svchost|conhost|WmiPrvSE|RtlS5Wake|OfficeClickToRun|NvTelemetry|nvcontainer|MsMpEng|SearchHost|RuntimeBroker|dwm|csrss|lsass|services|smss|wininit|winlogon|fontdrvhost|sihost|taskhostw|ctfmon|TiWorker|MoUsoCoreWorker|backgroundTaskHost|SecurityHealth|audiodg|spoolsv|dllhost|MicrosoftEdgeUpdate|jhi_service|igfx|Registry|Idle|NVDisplay|NVIDIA|NisSrv|MpDefender|Defender|WidgetService|Widgets|StartMenuExperienceHost|ShellExperienceHost|TextInputHost|SgrmBroker|WUDFHost|LocationNotificationWindows|CompPkgSrv|DeviceCensus|vmmem|Realtek|RtkAudio|HPSupport|HP\.|Intel|igcc|ibtsiva|AggregatorHost|OneDrive|PhoneExperience|YourPhone|Copilot|WmiApSrv|VSSVC|sppsvc|ApplicationFrameHost|SystemSettings|LockApp|smartscreen|MsSense|Sysmon|SearchIndexer|SearchProtocolHost|SearchFilterHost|wlanext|WmiPrvSE|upfc|MusNotification|usocoreworker|ctfmon", re.I)
NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def aplikasi_pengguna(n: str) -> bool:
    return n.lower().endswith(".exe") and not SISTEM.search(n)


def hari_dari(tgl: str) -> str:
    try:
        return NAMA_HARI[datetime.strptime(tgl[:10], "%Y-%m-%d").weekday()]
    except ValueError:
        return ""


def mb_ke_gb(v: str) -> float:
    return round((angka(v) or 0) / 1000, 2)


def redup(ws, kolom: str, awal: int, akhir: int) -> None:
    for r in range(awal, akhir + 1):
        ws[f"{kolom}{r}"].font = Font(name="Calibri", size=8, color="9AA5B8")


def kepala_biru(ws, baris: int, kolom0: int, judul_kolom: list[str]) -> None:
    for k, h_ in enumerate(judul_kolom, kolom0):
        c = ws.cell(baris, k, h_)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=AKSEN)
        c.alignment, c.border = Alignment(horizontal="center", wrap_text=True), TIPIS


KOMPUTER = sorted({d["nama_komputer"] for d in data})
hari_app = [h for h in hari_app if aplikasi_pengguna(h["aplikasi"])]

progres.tahap("menyusun data per jam")
# ---- Per Jam (data mentah per jam per PC) ----
pj = wb.create_sheet("Data Per Jam")
judul(pj, "Pemakaian per Jam per PC",
      "Jam = zona waktu PC, dari catatan SRUM. Menumpuk tiap PC dipindai. Filter kolom Komputer/Tanggal.", 9)
isi = [[j["nama_komputer"], j["jam"][:10], j["jam"][11:13], angka(j["cpu_giga_siklus"]),
        angka(j["disk_baca_mb"]), angka(j["disk_tulis_mb"]), angka(j["jaringan_mb"]),
        j["aplikasi_teratas"], f"{j['nama_komputer']}|{j['jam']}"] for j in jam]
akhir_pj = 4
if isi:
    akhir_pj = tabel(pj, 4, ["Komputer", "Tanggal", "Jam", "CPU (G siklus)", "Baca (MB)",
                             "Tulis (MB)", "Jaringan (MB)", "Aplikasi teratas", "Kunci"], isi,
                     [18, 12, 6, 14, 11, 11, 13, 60, 24])
    pj.freeze_panes = "A5"
    pj.auto_filter.ref = f"A4:I{akhir_pj}"
    redup(pj, "I", 5, akhir_pj)

progres.tahap("menyusun top aplikasi")
# ---- Top Aplikasi ----
ta = wb.create_sheet("Data Top App")
judul(ta, "Aplikasi Teratas per PC (30 hari, pindai terbaru)",
      "Proses sistem Windows disaring. Pilih PC lewat filter kolom Komputer, atau sheet Detail PC.", 8)
per_pc: dict[str, list[dict[str, str]]] = {}
for a in apl:
    if aplikasi_pengguna(a["aplikasi"]):
        per_pc.setdefault(a["nama_komputer"], []).append(a)
isi = []
for pc in sorted(per_pc):
    daftar = sorted(per_pc[pc], key=lambda x: -(angka(x["jam_aktif_30_hari"]) or 0))
    for n, a in enumerate(daftar[:20], 1):
        isi.append([pc, n, a["aplikasi"], angka(a["jam_aktif_30_hari"]),
                    round(angka(a["cpu_giga_siklus"]) or 0, 1), mb_ke_gb(a["disk_baca_mb"]),
                    mb_ke_gb(a["disk_tulis_mb"]), f"{pc}|{n}"])
akhir_ta = 4
if isi:
    akhir_ta = tabel(ta, 4, ["Komputer", "#", "Aplikasi", "Jam aktif", "CPU (G siklus)",
                             "Baca (GB)", "Tulis (GB)", "Kunci"], isi,
                     [18, 5, 40, 12, 14, 12, 12, 22])
    ta.freeze_panes = "A5"
    ta.auto_filter.ref = f"A4:H{akhir_ta}"
    ta.conditional_formatting.add(f"D5:D{akhir_ta}",
                                  DataBarRule(start_type="min", end_type="max", color=AKSEN))
    redup(ta, "H", 5, akhir_ta)

progres.tahap("menyusun riwayat aplikasi")
# ---- Riwayat Aplikasi (per hari per aplikasi) ----
ra = wb.create_sheet("Data Riwayat App")
judul(ra, "Riwayat Aplikasi per Hari (semua PC)",
      "Filter kolom Komputer/Tanggal, atau sheet Detail PC. Menumpuk tiap PC dipindai.", 10)
isi, rank = [], {}
for h in sorted(hari_app, key=lambda h: (h["nama_komputer"], h["tanggal"],
                                         -(angka(h["jam_aktif"]) or 0))):
    k = (h["nama_komputer"], h["tanggal"])
    rank[k] = rank.get(k, 0) + 1
    isi.append([h["nama_komputer"], h["lab"], h["tanggal"], hari_dari(h["tanggal"]), h["aplikasi"],
                angka(h["jam_aktif"]), round(angka(h["cpu_giga_siklus"]) or 0, 1),
                mb_ke_gb(h["disk_baca_mb"]), mb_ke_gb(h["disk_tulis_mb"]),
                f"{h['nama_komputer']}|{h['tanggal']}|{rank[k]}"])
akhir_ra = 4
if isi:
    akhir_ra = tabel(ra, 4, ["Komputer", "Lab", "Tanggal", "Hari", "Aplikasi", "Jam aktif",
                             "CPU (G siklus)", "Baca (GB)", "Tulis (GB)", "Kunci"], isi,
                     [18, 10, 12, 10, 36, 11, 14, 11, 11, 28])
    ra.freeze_panes = "A5"
    ra.auto_filter.ref = f"A4:J{akhir_ra}"
    ra.conditional_formatting.add(f"F5:F{akhir_ra}",
                                  DataBarRule(start_type="min", end_type="max", color=AKSEN))
    redup(ra, "J", 5, akhir_ra)

progres.tahap("menyusun riwayat harian")
# ---- Riwayat Harian (per PC per hari, terbaru di atas) ----
rh = wb.create_sheet("Data Riwayat Harian")
judul(rh, "Riwayat Pemakaian Harian per PC",
      "Menumpuk tiap PC dipindai ulang (SRUM hanya menyimpan ~30-60 hari, jadi pindai rutin).", 9)
per_tgl: dict[tuple[str, str], list[dict[str, str]]] = {}
for h in hari_app:
    per_tgl.setdefault((h["nama_komputer"], h["tanggal"]), []).append(h)
isi, nomor = [], {}
for h in sorted(harian, key=lambda x: (x["nama_komputer"], x["tanggal"]), reverse=True):
    pc = h["nama_komputer"]
    nomor[pc] = nomor.get(pc, 0) + 1
    apps = sorted(per_tgl.get((pc, h["tanggal"]), []), key=lambda x: -(angka(x["jam_aktif"]) or 0))
    isi.append([pc, h["tanggal"], hari_dari(h["tanggal"]), round(angka(h["cpu_giga_siklus"]) or 0),
                mb_ke_gb(h["disk_baca_mb"]), mb_ke_gb(h["disk_tulis_mb"]),
                mb_ke_gb(h["jaringan_mb"]),
                "; ".join(f"{x['aplikasi']} {angka(x['jam_aktif']) or 0:.1f} j" for x in apps[:5]),
                f"{pc}|{nomor[pc]}"])
akhir_h = 4
if isi:
    akhir_h = tabel(rh, 4, ["Komputer", "Tanggal", "Hari", "CPU (G siklus)", "Baca disk (GB)",
                            "Tulis disk (GB)", "Jaringan (GB)", "5 aplikasi teratas", "Kunci"], isi,
                    [18, 12, 10, 14, 14, 14, 14, 70, 22])
    rh.freeze_panes = "A5"
    rh.auto_filter.ref = f"A4:I{akhir_h}"
    redup(rh, "I", 5, akhir_h)

# ---- Daftar pilihan (tersembunyi) ----
dfr = wb.create_sheet("Daftar")
tanggal_semua = sorted({j["jam"][:10] for j in jam} | {h["tanggal"] for h in harian}, reverse=True)
for i, pc in enumerate(KOMPUTER, 1):
    dfr.cell(i, 1, pc)
for i, tg in enumerate(tanggal_semua, 1):
    dfr.cell(i, 2, tg)
dfr.sheet_state = "hidden"

progres.tahap("menyusun halaman Detail PC")
# ---- Detail PC: pilih PC dan tanggal ----
dp = wb.create_sheet("Detail PC", 2)
judul(dp, "Detail per PC", "Pilih PC dan tanggal di kotak kuning; semua tabel dan grafik menyesuaikan.", 14)
pc0 = KOMPUTER[0] if KOMPUTER else ""
tgl0 = max([j["jam"][:10] for j in jam if j["nama_komputer"] == pc0]
           or [h["tanggal"] for h in harian if h["nama_komputer"] == pc0] or [""])
for r, lab_, nilai in ((4, "Pilih PC", pc0), (5, "Pilih tanggal", tgl0)):
    dp.cell(r, 1, lab_).font = Font(bold=True, color=GELAP)
    c = dp.cell(r, 3, nilai)
    c.fill, c.font, c.number_format = PatternFill("solid", fgColor="FFF3B0"), Font(bold=True, size=12), "@"
    c.border = TIPIS
dv1 = DataValidation(type="list", formula1=f"=Daftar!$A$1:$A${max(len(KOMPUTER), 1)}", allow_blank=False)
dv2 = DataValidation(type="list", formula1=f"=Daftar!$B$1:$B${max(len(tanggal_semua), 1)}", allow_blank=False)
dp.add_data_validation(dv1)
dp.add_data_validation(dv2)
dv1.add("C4")
dv2.add("C5")
RS_AKHIR = 4 + len(data)


def cari_rs(kol: str) -> str:
    return (f"IFERROR(INDEX('Ringkasan PC'!${kol}$5:${kol}${RS_AKHIR},"
            f"MATCH($C$4,'Ringkasan PC'!$B$5:$B${RS_AKHIR},0)),\"-\")")


dp["E4"], dp["F4"] = "Model", "=" + cari_rs("D")
dp["E5"], dp["F5"] = "Gejala", "=" + cari_rs("N")
dp["A6"], dp["B6"] = "SSD sehat %", "=" + cari_rs("F")
dp["C6"], dp["D6"] = "Beban CPU %", "=" + cari_rs("I")
dp["E6"], dp["F6"] = "RAM terpakai %", "=" + cari_rs("J")
dp["A7"] = "Usulan C1 / C3 / C4"
dp["B7"] = "=" + cari_rs("O") + '&" / "&' + cari_rs("P") + '&" / "&' + cari_rs("Q")
dp["E7"], dp["F7"] = "Dasar C2", "=" + cari_rs("S")
for ref in ("A4", "A5", "E4", "E5", "A6", "C6", "E6", "A7", "E7"):
    dp[ref].font = Font(bold=True, color="5A6B85")
dp["F5"].alignment = dp["F7"].alignment = Alignment(wrap_text=True, vertical="top")
dp.row_dimensions[5].height = dp.row_dimensions[7].height = 42
dp["A9"], dp["H9"], dp["H24"] = ("Per jam pada tanggal terpilih", "Aplikasi teratas pada tanggal terpilih",
                                 "Aplikasi teratas 30 hari (pindai terbaru)")
dp["A44"] = "Ringkasan per hari (PC terpilih, terbaru di atas)"
for ref in ("A9", "H9", "H24", "A44"):
    dp[ref].font = Font(bold=True, size=12, color=GELAP)


def rng(sheet: str, kol: str, akhir: int) -> str:
    return f"'{sheet}'!${kol}$5:${kol}${akhir}"


kepala_biru(dp, 10, 1, ["Jam", "CPU (G siklus)", "Baca (MB)", "Tulis (MB)", "Jaringan (MB)",
                        "Aplikasi teratas jam itu"])
for h_ in range(24):
    r = 11 + h_
    kunci = f'$C$4&"|"&$C$5&" {h_:02d}"'
    dp.cell(r, 1, f"{h_:02d}:00").border = TIPIS
    for k, kol in zip((2, 3, 4, 5), "DEFG"):
        c = dp.cell(r, k, f"=SUMIFS({rng('Per Jam', kol, akhir_pj)},{rng('Per Jam', 'I', akhir_pj)},{kunci})")
        c.border, c.number_format = TIPIS, "#,##0.0"
    c = dp.cell(r, 6, f'=IFERROR(INDEX({rng("Data Per Jam", "H", akhir_pj)},'
                      f'MATCH({kunci},{rng("Data Per Jam", "I", akhir_pj)},0)),"")')
    c.border = TIPIS
dp.conditional_formatting.add("B11:B34", DataBarRule(start_type="num", start_value=0, end_type="max",
                                                     color=AKSEN))
for br in (10, 25):
    kepala_biru(dp, br, 8, ["#", "Aplikasi", "Jam aktif", "CPU (G)", "Baca (GB)", "Tulis (GB)"])
for n in range(1, 11):
    r = 10 + n
    kunci = f'$C$4&"|"&$C$5&"|{n}"'
    dp.cell(r, 8, n).border = TIPIS
    for k, kol in zip(range(9, 14), "EFGHI"):
        dp.cell(r, k, f'=IFERROR(INDEX({rng("Data Riwayat App", kol, akhir_ra)},'
                      f'MATCH({kunci},{rng("Data Riwayat App", "J", akhir_ra)},0)),"")').border = TIPIS
for n in range(1, 16):
    r = 25 + n
    kunci = f'$C$4&"|{n}"'
    dp.cell(r, 8, n).border = TIPIS
    for k, kol in zip(range(9, 14), "CDEFG"):
        dp.cell(r, k, f'=IFERROR(INDEX({rng("Data Top App", kol, akhir_ta)},'
                      f'MATCH({kunci},{rng("Data Top App", "H", akhir_ta)},0)),"")').border = TIPIS
kepala_biru(dp, 45, 1, ["Tanggal", "CPU (G siklus)", "Baca (GB)", "Tulis (GB)", "Jaringan (GB)",
                        "5 aplikasi teratas"])
for n in range(1, 91):
    r = 45 + n
    m = f'MATCH($C$4&"|{n}",{rng("Data Riwayat Harian", "I", akhir_h)},0)'
    dp.cell(r, 1, f'=IFERROR(INDEX({rng("Data Riwayat Harian", "B", akhir_h)},{m})&" "&'
                  f'INDEX({rng("Data Riwayat Harian", "C", akhir_h)},{m}),"")').border = TIPIS
    for k, kol in zip(range(2, 6), "DEFG"):
        c = dp.cell(r, k, f'=IFERROR(INDEX({rng("Data Riwayat Harian", kol, akhir_h)},{m}),"")')
        c.border, c.number_format = TIPIS, "#,##0.0"
    dp.cell(r, 6, f'=IFERROR(INDEX({rng("Data Riwayat Harian", "H", akhir_h)},{m}),"")').border = TIPIS
for kol, w in zip("ABCDEFGHIJKLMN", [20, 15, 13, 13, 14, 62, 3, 5, 34, 11, 10, 11, 11, 3]):
    dp.column_dimensions[kol].width = w
dp.sheet_view.showGridLines = False
for judul_g, kol_a, kol_b, baris_a, baris_b, jangkar in (
        ("CPU per jam (G siklus), PC dan tanggal terpilih", 2, 2, 10, 34, "P4"),
        ("Baca vs tulis disk per jam (MB)", 3, 4, 10, 34, "P19"),
        ("Baca vs tulis disk per hari (GB, 30 hari terbaru)", 3, 4, 45, 75, "P34")):
    g = BarChart()
    g.type, g.title, g.height, g.width, g.varyColors = "col", judul_g, 7, 18, False
    g.add_data(Reference(dp, min_col=kol_a, max_col=kol_b, min_row=baris_a, max_row=baris_b),
               titles_from_data=True)
    g.set_categories(Reference(dp, min_col=1, min_row=baris_a + 1, max_row=baris_b))
    if kol_a == kol_b:
        g.legend = None
    dp.add_chart(g, jangkar)


progres.tahap("menyusun tampilan per PC")
# ---- Tampilan per PC: tiap tab punya pilihan PC (dan tanggal) ----
def tampilan(nama, judul_t, sub, kepala_k, lebar, jml, sumber, akhir_s, kol_kunci, kolom, kunci, pakai_tgl):
    v = wb.create_sheet(nama, 2)
    judul(v, judul_t, sub, len(kepala_k) + 1)
    v.cell(4, 1, "Pilih PC").font = Font(bold=True, color=GELAP)
    pilihan = [(4, pc0)] + ([(5, tgl0)] if pakai_tgl else [])
    for r, nilai in pilihan:
        v.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
        c = v.cell(r, 2, nilai)
        c.fill, c.font, c.number_format = PatternFill("solid", fgColor="FFF3B0"), Font(bold=True, size=12), "@"
        c.border = TIPIS
    if pakai_tgl:
        v.cell(5, 1, "Pilih tanggal").font = Font(bold=True, color=GELAP)
    d1 = DataValidation(type="list", formula1=f"=Daftar!$A$1:$A${max(len(KOMPUTER), 1)}", allow_blank=False)
    v.add_data_validation(d1)
    d1.add("B4")
    if pakai_tgl:
        d2 = DataValidation(type="list", formula1=f"=Daftar!$B$1:$B${max(len(tanggal_semua), 1)}", allow_blank=False)
        v.add_data_validation(d2)
        d2.add("B5")
    kepala_biru(v, 7, 1, kepala_k)
    for n in range(1, jml + 1):
        r = 7 + n
        m = f"MATCH({kunci(n)},{rng(sumber, kol_kunci, akhir_s)},0)"
        for k, (kol, fmt) in enumerate(kolom, 1):
            if kol == "#":
                c = v.cell(r, k, n)
            else:
                c = v.cell(r, k, f'=IFERROR(INDEX({rng(sumber, kol, akhir_s)},{m}),"")')
            c.border = TIPIS
            if fmt:
                c.number_format = fmt
    for k, w in enumerate(lebar, 1):
        v.column_dimensions[get_column_letter(k)].width = w
    v.freeze_panes = "A8"
    v.sheet_view.showGridLines = False
    return v


tampilan("Top Aplikasi", "Aplikasi Teratas per PC (30 hari)", "Pilih PC di kotak kuning. Proses sistem disaring.",
         ["#", "Aplikasi", "Jam aktif", "CPU (G siklus)", "Baca (GB)", "Tulis (GB)"], [16, 40, 12, 14, 12, 12], 20,
         "Data Top App", akhir_ta, "H", [("#", ""), ("C", ""), ("D", "0.0"), ("E", "#,##0.0"), ("F", "0.00"), ("G", "0.00")],
         lambda n: f'$B$4&"|{n}"', False)
tampilan("Riwayat Aplikasi", "Riwayat Aplikasi per Hari", "Pilih PC dan tanggal di kotak kuning.",
         ["#", "Aplikasi", "Jam aktif", "CPU (G siklus)", "Baca (GB)", "Tulis (GB)"], [16, 40, 12, 14, 12, 12], 40,
         "Data Riwayat App", akhir_ra, "J", [("#", ""), ("E", ""), ("F", "0.0"), ("G", "#,##0.0"), ("H", "0.00"), ("I", "0.00")],
         lambda n: f'$B$4&"|"&$B$5&"|{n}"', True)
tampilan("Riwayat Harian", "Riwayat Pemakaian Harian", "Pilih PC di kotak kuning; terbaru di atas.",
         ["Tanggal", "Hari", "CPU (G siklus)", "Baca (GB)", "Tulis (GB)", "Jaringan (GB)", "5 aplikasi teratas"],
         [20, 12, 14, 12, 12, 13, 80], 90, "Data Riwayat Harian", akhir_h, "I",
         [("B", ""), ("C", ""), ("D", "#,##0"), ("E", "0.00"), ("F", "0.00"), ("G", "0.00"), ("H", "")],
         lambda n: f'$B$4&"|{n}"', False)
tampilan("Per Jam", "Pemakaian per Jam", "Pilih PC dan tanggal di kotak kuning.",
         ["Jam", "CPU (G siklus)", "Baca (MB)", "Tulis (MB)", "Jaringan (MB)", "Aplikasi teratas jam itu"],
         [16, 14, 12, 12, 12, 70], 24, "Data Per Jam", akhir_pj, "I",
         [("C", "00"), ("D", "#,##0.0"), ("E", "#,##0.0"), ("F", "#,##0.0"), ("G", "#,##0.0"), ("H", "")],
         lambda n: f'$B$4&"|"&$B$5&" {n - 1:02d}"', True)
for _n in ("Data Per Jam", "Data Top App", "Data Riwayat App", "Data Riwayat Harian"):
    wb[_n].sheet_state = "hidden"

progres.tahap("menyusun hasil pindai lengkap")
# ---- Hasil lengkap ----
mentah = wb.create_sheet("Hasil Pindai Lengkap")
tabel(mentah, 1, list(data[0]), [list(d.values()) for d in data], [18] * len(data[0]))
mentah.freeze_panes = "C2"

progres.tahap("menyusun dashboard dan grafik")
# ---- Dashboard ----
db = wb.create_sheet("Dashboard", 0)
judul(db, "Dashboard SiPeKa Lab",
      f"Prioritas perbaikan PC laboratorium · diperbarui {datetime.now():%d %b %Y %H:%M}", 12)
ssd = [x for x in (angka(d["ssd_sehat_persen"]) for d in data) if x is not None]
cpu = [x for x in (angka(d["beban_cpu_rata"]) for d in data) if x is not None]
kartu(db, 1, "PC terdata", len(data))
kartu(db, 3, "Perlu perhatian", sum(perlu_perhatian(d) for d in data))
kartu(db, 5, "Rata-rata SSD sehat", f"{sum(ssd) / len(ssd):.0f}%" if ssd else "-")
kartu(db, 7, "Rata-rata beban CPU", f"{sum(cpu) / len(cpu):.0f}%" if cpu else "-")
kartu(db, 9, "Hari riwayat", len({h["tanggal"] for h in harian}))
db.cell(7, 1, "Daftar PC (paling perlu perhatian di atas)").font = Font(bold=True, size=12,
                                                                        color=GELAP)
urut = sorted(data, key=lambda d: (-(angka(d["usul_c1"]) or 0), -(angka(d["usul_c4"]) or 0)))
isi = [[d["nama_komputer"], d["lab"], angka(d["usul_c1"]), angka(d["usul_c3"]),
        angka(d["usul_c4"]), angka(d["usul_c5"]), d["gejala_terdeteksi"]] for d in urut]
akhir = tabel(db, 8, ["Komputer", "Lab", "C1", "C3", "C4", "C5", "Gejala"], isi,
              [18, 10, 8, 8, 8, 8, 13, 13, 13, 13, 13, 13])
db.merge_cells(start_row=8, start_column=7, end_row=8, end_column=11)
db.cell(8, 12, "Detail").font = Font(bold=True, color="FFFFFF")
db.cell(8, 12).fill = PatternFill("solid", fgColor=AKSEN)
db.cell(8, 12).alignment = Alignment(horizontal="center", vertical="center")
for r in range(9, akhir + 1):
    db.merge_cells(start_row=r, start_column=7, end_row=r, end_column=11)
    lk = db.cell(r, 12, "Buka »")
    lk.hyperlink = "#'Detail PC'!A1"
    lk.font = Font(color="0563C1", underline="single")
    lk.alignment = Alignment(horizontal="center", vertical="top")
    db.row_dimensions[r].height = 48
for kol in ("C", "D", "E", "F"):
    db.conditional_formatting.add(f"{kol}9:{kol}{akhir}",
                                  CellIsRule(operator="greaterThanOrEqual", formula=["4"], fill=merah))
    db.conditional_formatting.add(f"{kol}9:{kol}{akhir}",
                                  CellIsRule(operator="equal", formula=["3"], fill=kuning))

grafik = BarChart()
grafik.type, grafik.title, grafik.height, grafik.width = "col", "Usulan C1, C3, C4 per PC", 8, 16
grafik.add_data(Reference(db, min_col=3, max_col=5, min_row=8, max_row=akhir), titles_from_data=True)
grafik.set_categories(Reference(db, min_col=1, min_row=9, max_row=akhir))
db.add_chart(grafik, f"A{akhir + 3}")
if harian:
    per_hari: dict[str, list[float]] = {}
    for h in harian:
        t = per_hari.setdefault(h["tanggal"], [0.0, 0.0, 0.0])
        t[0] += angka(h["cpu_giga_siklus"]) or 0
        t[1] += (angka(h["disk_baca_mb"]) or 0) / 1000
        t[2] += (angka(h["disk_tulis_mb"]) or 0) / 1000
    for k, h in enumerate(["Tanggal", "CPU semua PC (G siklus)", "Baca disk semua PC (GB)",
                           "Tulis disk semua PC (GB)"], 11):
        c = rh.cell(4, k, h)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=GELAP)
        c.alignment = Alignment(wrap_text=True, horizontal="center")
        rh.column_dimensions[get_column_letter(k)].width = 16
    for i, (tgl, v) in enumerate(sorted(per_hari.items()), 5):
        for k, x in enumerate([tgl, round(v[0]), round(v[1], 1), round(v[2], 1)], 11):
            rh.cell(i, k, x)
    ujung = 4 + len(per_hari)
    garis = LineChart()
    garis.title, garis.height, garis.width = "Beban harian CPU, semua PC (G siklus)", 8, 16
    garis.add_data(Reference(rh, min_col=12, min_row=4, max_row=ujung), titles_from_data=True)
    garis.set_categories(Reference(rh, min_col=11, min_row=5, max_row=ujung))
    db.add_chart(garis, f"G{akhir + 3}")
    gb = BarChart()
    gb.type, gb.title, gb.height, gb.width = "col", "Baca vs tulis disk per hari (GB)", 8, 16
    gb.add_data(Reference(rh, min_col=13, max_col=14, min_row=4, max_row=ujung), titles_from_data=True)
    gb.set_categories(Reference(rh, min_col=11, min_row=5, max_row=ujung))
    db.add_chart(gb, f"A{akhir + 21}")

garis_halus = [c for ch in db._charts if isinstance(ch, LineChart) for c in ch.series]
for sr in garis_halus:
    sr.smooth = False
for ch in db._charts:
    ch.varyColors = False
    ch.legend = None if isinstance(ch, LineChart) else ch.legend
for sh in (db, rs, ta, rh):
    sh.page_setup.orientation = "landscape"
    sh.page_setup.fitToWidth = 1
    sh.page_setup.fitToHeight = 0
    sh.sheet_properties.pageSetUpPr.fitToPage = True
wb.active = 0
keluar = uas / f"Data_Lab_{datetime.now():%d%b_%H%M}.xlsx"
progres.tahap("menyimpan berkas (tahap terlama, jangan ditutup)")
wb.save(keluar)
progres.selesai()
print(f"{len(data)} komputer, {len(hari_app)} baris aplikasi-per-hari, {len(harian)} baris harian"
      f" -> {keluar}")
print("C2: dari Jadwal Praktikum bila diisi, jika tidak dari pemakaian harian. Semua usulan: konfirmasi laboran.")
