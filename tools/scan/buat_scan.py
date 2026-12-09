"""Buat dua pemindai (CRLF) dari templat. Token diambil dari backend/.env.

Pakai: python tools/scan/buat_scan.py <url_api_scan> <folder_keluaran> [NamaLab]
Hasil 4 berkas: SCAN_<Lab> (hapus diri), SCAN_TETAP_<Lab>, SCAN_MATI_<Lab> (hapus diri
+ komputer dimatikan setelah data terkirim), SCAN_TETAP_MATI_<Lab>.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
baris_env = (ROOT / "backend" / ".env").read_text().splitlines()
env = dict(x.split("=", 1) for x in baris_env if "=" in x)
baris = (ROOT / "tools" / "scan" / "scan_template.bat").read_bytes().splitlines()
isi = b"".join(b + bytes([13, 10]) for b in baris)
isi = isi.replace(b"__SERVER__", sys.argv[1].encode())
isi = isi.replace(b"__TOKEN__", env["INGEST_TOKEN"].encode())
folder = Path(sys.argv[2])
folder.mkdir(parents=True, exist_ok=True)
lab = sys.argv[3] if len(sys.argv) > 3 else "Lab"
VARIAN = ((f"SCAN_{lab}.bat", b"1", b"0"), (f"SCAN_TETAP_{lab}.bat", b"0", b"0"),
          (f"SCAN_MATI_{lab}.bat", b"1", b"1"), (f"SCAN_TETAP_MATI_{lab}.bat", b"0", b"1"))
for nama, hapus, mati in VARIAN:
    (folder / nama).write_bytes(isi.replace(b"__HAPUS__", hapus).replace(b"__MATI__", mati))
