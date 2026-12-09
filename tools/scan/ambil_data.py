"""Unduh hasil pindai dan masukkan ke formulir Excel. Berkas baru tiap kali, isian lama aman.

Pakai: python tools/scan/ambil_data.py <folder_UAS>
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
from openpyxl.styles import Alignment, Border, Font, Side

ROOT = Path(__file__).resolve().parents[2]
baris_env = (ROOT / "backend" / ".env").read_text().splitlines()
env = dict(x.split("=", 1) for x in baris_env if "=" in x)
dasar = os.environ.get("SIPEKA_URL", "https://sipeka-lab.vercel.app")
url = f"{dasar}/api/scan.csv?" + urllib.parse.urlencode({"token": env["ADMIN_TOKEN"]})
permintaan = urllib.request.Request(url, headers={"User-Agent": "sipeka-lab"})
with urllib.request.urlopen(permintaan, timeout=60) as r:
    data = list(csv.DictReader(io.StringIO(r.read().decode("utf-8"))))
if not data:
    sys.exit("Database masih kosong: belum ada komputer yang dipindai.")

uas = Path(sys.argv[1])
wb = load_workbook(uas / "Form_Pengumpulan_Data_Lab.xlsx")
ws = wb["Data Unit"]
for i, d in enumerate(data, 1):
    spek = f"{d['cpu']}, RAM {d['ram_gb']} GB, {d['disk']}"
    isi = [i, d["nama_komputer"], d["lab"], f"{d['merek']} {d['model']}", spek,
           d["tahun_perkiraan"], d["gejala_terdeteksi"], d["usul_c1"], "", d["usul_c3"],
           d["usul_c4"], d["usul_c5"], "Usulan pindai (konfirmasi laboran)", d["waktu_utc"][:10]]
    for k, v in enumerate(isi, 1):
        if isinstance(v, str) and v.isdigit():
            v = int(v)
        c = ws.cell(i + 1, k, v)
        c.border = Border(*[Side(style="thin")] * 4)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        c.font = Font(name="Times New Roman")

mentah = wb.create_sheet("Hasil Pindai Lengkap")
mentah.append(list(data[0]))
for d in data:
    mentah.append(list(d.values()))

keluar = uas / f"Data_Lab_{datetime.now():%d%b_%H%M}.xlsx"
wb.save(keluar)
print(f"{len(data)} komputer disimpan ke {keluar}")
print("Isi sendiri C2. C1, C3, C4, C5 adalah usulan: minta laboran/teknisi memeriksa.")
