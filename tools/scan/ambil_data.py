"""Unduh hasil pindai dan buat Excel rapi + dashboard. Berkas baru tiap kali, isian lama aman.

Pakai: python tools/scan/ambil_data.py <folder_UAS>
Isi: Dashboard, Ringkasan PC, Data Unit (formulir), Top Aplikasi, Riwayat Harian, Hasil Pindai Lengkap.
"""
import csv
import io
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[2]
baris_env = (ROOT / "backend" / ".env").read_text().splitlines()
env = dict(x.split("=", 1) for x in baris_env if "=" in x)
DASAR = os.environ.get("SIPEKA_URL", "https://sipeka-lab.vercel.app")
GELAP, AKSEN, MUDA, ABU = "1F3A5F", "2F80ED", "EAF2FF", "F5F7FA"
TIPIS = Border(*[Side(style="thin", color="D0D7E2")] * 4)


def ambil(jalur: str) -> list[dict[str, str]]:
    url = f"{DASAR}/api/{jalur}?" + urllib.parse.urlencode({"token": env["ADMIN_TOKEN"]})
    req = urllib.request.Request(url, headers={"User-Agent": "sipeka-lab"})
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
    sys.exit("Database masih kosong: belum ada komputer yang dipindai.")
apl, harian = ambil("scan_app.csv"), ambil("scan_harian.csv")
hari_app = ambil("scan_app_harian.csv")
_dobel = {n for n in (d["nama_komputer"] for d in data) if sum(
    x["nama_komputer"] == n for x in data) > 1}
LABEL = {d["id_perangkat"]: (f"{d['nama_komputer']} (SN {d['nomor_seri'][-4:]})"
                             if d["nama_komputer"] in _dobel else d["nama_komputer"]) for d in data}
for _daftar in (data, apl, harian, hari_app):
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

# ---- Top Aplikasi ----
ta = wb.create_sheet("Top Aplikasi")
judul(ta, "Aplikasi Teraktif per PC (30 hari terakhir, snapshot terbaru)",
      "Sumber: SRUM Windows. Jam aktif = lama proses berjalan; tidak semua proses dipakai pengguna.", 7)
per_pc: dict[str, list[dict[str, str]]] = {}
for a in apl:
    per_pc.setdefault(a["nama_komputer"], []).append(a)
isi = []
for pc, daftar in per_pc.items():
    daftar.sort(key=lambda x: -(angka(x["jam_aktif_30_hari"]) or 0))
    for n, a in enumerate(daftar[:15], 1):
        isi.append([pc, n, a["aplikasi"], angka(a["jam_aktif_30_hari"]),
                    round(angka(a["cpu_giga_siklus"]) or 0, 1),
                    round((angka(a["disk_baca_mb"]) or 0) / 1000, 2),
                    round((angka(a["disk_tulis_mb"]) or 0) / 1000, 2)])
if isi:
    akhir_a = tabel(ta, 4, ["Komputer", "#", "Aplikasi", "Jam aktif", "CPU (G siklus)",
                            "Baca (GB)", "Tulis (GB)"], isi, [18, 5, 40, 12, 14, 12, 12])
    ta.freeze_panes = "A5"
    ta.auto_filter.ref = f"A4:G{akhir_a}"
    ta.conditional_formatting.add(f"D5:D{akhir_a}",
                                  DataBarRule(start_type="min", end_type="max", color=AKSEN))

# ---- Riwayat Harian ----
rh = wb.create_sheet("Riwayat Harian")
judul(rh, "Riwayat Pemakaian Harian per PC",
      "Menumpuk tiap PC dipindai ulang (SRUM hanya menyimpan ~30-60 hari, jadi pindai rutin).", 6)
isi = [[h["nama_komputer"], h["tanggal"], round(angka(h["cpu_giga_siklus"]) or 0),
        round((angka(h["disk_baca_mb"]) or 0) / 1000, 2),
        round((angka(h["disk_tulis_mb"]) or 0) / 1000, 2),
        round((angka(h["jaringan_mb"]) or 0) / 1000, 2)] for h in harian]
akhir_h = 4
if isi:
    akhir_h = tabel(rh, 4, ["Komputer", "Tanggal", "CPU (G siklus)", "Baca disk (GB)",
                            "Tulis disk (GB)", "Jaringan (GB)"], isi, [18, 12, 15, 14, 14, 14])
    rh.freeze_panes = "A5"
    rh.auto_filter.ref = f"A4:F{akhir_h}"


# ---- Riwayat Aplikasi (semua PC, per hari per aplikasi) ----
NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def hari_dari(tgl: str) -> str:
    try:
        return NAMA_HARI[datetime.strptime(tgl, "%Y-%m-%d").weekday()]
    except ValueError:
        return ""


ra = wb.create_sheet("Riwayat Aplikasi")
judul(ra, "Riwayat Aplikasi per Hari (semua PC)",
      "Filter kolom Komputer/Tanggal untuk melihat PC dan hari tertentu. Menumpuk tiap PC dipindai.", 9)
isi = [[h["nama_komputer"], h["lab"], h["tanggal"], hari_dari(h["tanggal"]), h["aplikasi"],
        angka(h["jam_aktif"]), round(angka(h["cpu_giga_siklus"]) or 0, 1),
        round((angka(h["disk_baca_mb"]) or 0) / 1000, 2),
        round((angka(h["disk_tulis_mb"]) or 0) / 1000, 2)] for h in hari_app]
if isi:
    akhir_ra = tabel(ra, 4, ["Komputer", "Lab", "Tanggal", "Hari", "Aplikasi", "Jam aktif",
                             "CPU (G siklus)", "Baca (GB)", "Tulis (GB)"], isi,
                     [18, 10, 12, 10, 36, 11, 14, 11, 11])
    ra.freeze_panes = "A5"
    ra.auto_filter.ref = f"A4:I{akhir_ra}"
    ra.conditional_formatting.add(f"F5:F{akhir_ra}",
                                  DataBarRule(start_type="min", end_type="max", color=AKSEN))

# ---- Satu sheet per PC ----
nama_sheet: dict[str, str] = {}
for d in data:
    pc = d["nama_komputer"]
    nama = "PC " + "".join(ch for ch in pc if ch not in '[]:*?/\\')[:26]
    while nama in wb.sheetnames:
        nama += "_"
    nama_sheet[pc] = nama
    sp = wb.create_sheet(nama)
    judul(sp, f"Detail {pc}", f"{d['merek']} {d['model']} · Lab {d['lab']} · dipindai {d['waktu_utc']} UTC", 8)
    kartu(sp, 1, "SSD sehat", f"{d['ssd_sehat_persen']}%" if d["ssd_sehat_persen"] else "-")
    kartu(sp, 3, "Beban CPU", f"{d['beban_cpu_rata']}%" if d["beban_cpu_rata"] else "-")
    kartu(sp, 5, "RAM terpakai", f"{d['beban_ram_persen']}%" if d["beban_ram_persen"] else "-")
    kartu(sp, 7, "Mati paksa SSD", "-")
    import re as _re
    paksa = _re.findall(r"mati paksa (\d+)", d["disk_smart"])
    sp.cell(5, 7, max(map(int, paksa)) if paksa else "-")
    sp.cell(7, 1, "Kondisi").font = Font(bold=True, size=12, color=GELAP)
    info = [("CPU", d["cpu"]), ("RAM / disk", f"{d['ram_gb']} GB · {d['disk']}"),
            ("Sisa C", d["sisa_c_gb"] + " GB"), ("OS", d["os"]), ("Disk (SMART)", d["disk_smart"]),
            ("Gejala", d["gejala_terdeteksi"]), ("Usulan C1/C3/C4/C5",
             f"{d['usul_c1']} / {d['usul_c3']} / {d['usul_c4']} / {d['usul_c5']}"),
            ("Aplikasi sering dipakai", d["app_sering_dipakai"]),
            ("Aplikasi paling berat CPU", d["srum_app_cpu"]), ("Aplikasi paling berat disk", d["srum_app_disk"])]
    for n, (k, v) in enumerate(info, 8):
        sp.cell(n, 1, k).font = Font(bold=True, color="5A6B85")
        sp.merge_cells(start_row=n, start_column=2, end_row=n, end_column=8)
        c = sp.cell(n, 2, v)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        sp.row_dimensions[n].height = 30 if len(str(v)) > 90 else 18
    for k, w in enumerate([22, 14, 14, 14, 14, 14, 14, 14], 1):
        sp.column_dimensions[get_column_letter(k)].width = w
    mulai = 8 + len(info) + 1
    sp.cell(mulai, 1, "Ringkasan per hari (aplikasi teratas tiap hari)").font = Font(
        bold=True, size=12, color=GELAP)
    pc_hari = [h for h in harian if h["nama_komputer"] == pc]
    pc_app = [h for h in hari_app if h["nama_komputer"] == pc]
    per_tgl: dict[str, list[dict[str, str]]] = {}
    for h in pc_app:
        per_tgl.setdefault(h["tanggal"], []).append(h)
    ringkas = []
    for tgl in sorted({h["tanggal"] for h in pc_hari} | set(per_tgl), reverse=True):
        hh = next((x for x in pc_hari if x["tanggal"] == tgl), None)
        apps = sorted(per_tgl.get(tgl, []), key=lambda x: -(angka(x["jam_aktif"]) or 0))
        ringkas.append([tgl, hari_dari(tgl), round(angka(hh["cpu_giga_siklus"]) or 0) if hh else None,
                        round((angka(hh["disk_baca_mb"]) or 0) / 1000, 2) if hh else None,
                        round((angka(hh["disk_tulis_mb"]) or 0) / 1000, 2) if hh else None,
                        round((angka(hh["jaringan_mb"]) or 0) / 1000, 2) if hh else None,
                        round(sum(angka(x["jam_aktif"]) or 0 for x in apps), 1) or None,
                        "; ".join(f"{x['aplikasi']} {angka(x['jam_aktif']):.1f} jam" for x in apps[:5])])
    ujung = mulai + 1 + len(ringkas)
    if ringkas:
        tabel(sp, mulai + 1, ["Tanggal", "Hari", "CPU (G siklus)", "Baca disk (GB)", "Tulis disk (GB)",
                              "Jaringan (GB)", "Total jam app", "5 aplikasi teratas"], ringkas,
              [22, 14, 14, 14, 14, 14, 14, 60])
        sp.column_dimensions["H"].width = 95
        for rr in range(mulai + 2, ujung + 1):
            sp.row_dimensions[rr].height = 44
        sp.auto_filter.ref = f"A{mulai + 1}:H{ujung}"
        grafik_pc = BarChart()
        grafik_pc.type, grafik_pc.title, grafik_pc.height, grafik_pc.width = "col", f"Baca vs tulis disk per hari - {pc} (GB)", 7, 18
        grafik_pc.add_data(Reference(sp, min_col=4, max_col=5, min_row=mulai + 1, max_row=ujung),
                           titles_from_data=True)
        grafik_pc.set_categories(Reference(sp, min_col=1, min_row=mulai + 2, max_row=ujung))
        grafik_pc.varyColors = False
        sp.add_chart(grafik_pc, f"J{mulai}")
    rinci = ujung + 3
    sp.cell(rinci - 1, 1, "Rincian: tanggal, aplikasi, dan jam (filter kolom Tanggal untuk pilih hari)").font = Font(
        bold=True, size=12, color=GELAP)
    isi_r = [[h["tanggal"], hari_dari(h["tanggal"]), h["aplikasi"], angka(h["jam_aktif"]),
              round(angka(h["cpu_giga_siklus"]) or 0, 1), round((angka(h["disk_baca_mb"]) or 0) / 1000, 2),
              round((angka(h["disk_tulis_mb"]) or 0) / 1000, 2)]
             for h in sorted(pc_app, key=lambda x: (x["tanggal"], -(angka(x["jam_aktif"]) or 0)), reverse=True)]
    if isi_r:
        akhir_r = tabel(sp, rinci, ["Tanggal", "Hari", "Aplikasi", "Jam aktif", "CPU (G siklus)",
                                    "Baca (GB)", "Tulis (GB)"], isi_r, [22, 14, 14, 14, 14, 14, 14])
        sp.column_dimensions["C"].width = 36
        sp.conditional_formatting.add(f"D{rinci + 1}:D{akhir_r}",
                                      DataBarRule(start_type="min", end_type="max", color=AKSEN))
        if not ringkas:
            sp.auto_filter.ref = f"A{rinci}:G{akhir_r}"
    sp.sheet_view.showGridLines = False
    sp.page_setup.orientation = "landscape"
    sp.page_setup.fitToWidth = 1
    sp.page_setup.fitToHeight = 0
    sp.sheet_properties.pageSetUpPr.fitToPage = True

# ---- Hasil lengkap ----
mentah = wb.create_sheet("Hasil Pindai Lengkap")
tabel(mentah, 1, list(data[0]), [list(d.values()) for d in data], [18] * len(data[0]))
mentah.freeze_panes = "C2"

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
    tuju = nama_sheet[urut[r - 9]["nama_komputer"]]
    lk = db.cell(r, 12, "Buka »")
    lk.hyperlink = f"#'{tuju}'!A1"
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
                           "Tulis disk semua PC (GB)"], 8):
        c = rh.cell(4, k, h)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=GELAP)
        c.alignment = Alignment(wrap_text=True, horizontal="center")
        rh.column_dimensions[get_column_letter(k)].width = 16
    for i, (tgl, v) in enumerate(sorted(per_hari.items()), 5):
        for k, x in enumerate([tgl, round(v[0]), round(v[1], 1), round(v[2], 1)], 8):
            rh.cell(i, k, x)
    ujung = 4 + len(per_hari)
    garis = LineChart()
    garis.title, garis.height, garis.width = "Beban harian CPU, semua PC (G siklus)", 8, 16
    garis.add_data(Reference(rh, min_col=9, min_row=4, max_row=ujung), titles_from_data=True)
    garis.set_categories(Reference(rh, min_col=8, min_row=5, max_row=ujung))
    db.add_chart(garis, f"G{akhir + 3}")
    gb = BarChart()
    gb.type, gb.title, gb.height, gb.width = "col", "Baca vs tulis disk per hari (GB)", 8, 16
    gb.add_data(Reference(rh, min_col=10, max_col=11, min_row=4, max_row=ujung), titles_from_data=True)
    gb.set_categories(Reference(rh, min_col=8, min_row=5, max_row=ujung))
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
wb.save(keluar)
print(f"{len(data)} komputer, {len(hari_app)} baris aplikasi-per-hari, {len(harian)} baris harian"
      f" -> {keluar}")
print("C2: dari Jadwal Praktikum bila diisi, jika tidak dari pemakaian harian. Semua usulan: konfirmasi laboran.")
