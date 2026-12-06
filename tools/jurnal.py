"""Alat bantu jurnal kerja harian. Alat ini TIDAK menulis isi jurnal.

Anda mengetik sendiri kegiatan, hasil, dan kendala. Alat ini hanya:
  - menanyakan isian satu per satu dan menyimpannya (docs/jurnal/<nama>.json),
  - menawarkan nomor commit nyata pada hari itu dari riwayat git sebagai bukti,
  - menolak tanggal di masa depan dan menandai entri tanggal lampau sebagai "diisi menyusul",
  - menyusun semuanya menjadi berkas Word siap kumpul.

Pemakaian (dari folder repo):
  python tools/jurnal.py tambah                          # tambah entri hari ini
  python tools/jurnal.py tambah --tanggal 2026-12-05     # entri terlambat, otomatis diberi tanda
  python tools/jurnal.py buat                            # hasilkan docs/jurnal/<nama>.docx
  python tools/jurnal.py lihat                           # tampilkan entri
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "docs" / "jurnal"
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip()


def profil() -> dict:
    nama = git("config", "user.name") or input("Nama lengkap: ").strip()
    slug = re.sub(r"[^a-z0-9]+", "-", nama.lower()).strip("-")
    f = DIR / f"{slug}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    print(f"Jurnal baru untuk {nama}.")
    return {"nama": nama, "slug": slug, "nim": input("NIM: ").strip(),
            "peran": input("Peran di proyek: ").strip(), "entri": []}


def simpan(p: dict) -> Path:
    DIR.mkdir(parents=True, exist_ok=True)
    f = DIR / f"{p['slug']}.json"
    f.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    return f


def wajib(label: str) -> str:
    while True:
        v = input(f"{label}: ").strip()
        if len(v) >= 8:
            return v
        print("  Tulis minimal satu kalimat dengan kata-kata Anda sendiri.")


def tambah(tgl_arg: str | None) -> None:
    p = profil()
    hari_ini = date.today()
    tgl = datetime.strptime(tgl_arg, "%Y-%m-%d").date() if tgl_arg else hari_ini
    if tgl > hari_ini:
        sys.exit("Tanggal di masa depan tidak diperbolehkan.")
    menyusul = tgl < hari_ini
    if menyusul:
        print(f"Tanggal {tgl} sudah lewat. Entri ditandai 'diisi menyusul' agar jujur terhadap waktu penulisan.")
    print(f"\nEntri untuk {HARI[tgl.weekday()]}, {tgl.isoformat()}. Tulis dengan kata-kata sendiri.\n")
    waktu = input("Waktu (contoh 19.00-21.00): ").strip()
    kegiatan = wajib("Kegiatan yang dikerjakan")
    hasil = wajib("Hasil atau keluaran")
    kendala = input("Kendala dan cara mengatasi (kosongkan bila tidak ada; tulis yang gagal bila ada): ").strip()
    me = git("config", "user.name")
    log = git("log", f"--author={me}", f"--since={tgl} 00:00", f"--until={tgl} 23:59", "--format=%h %s") if me else ""
    bukti = ""
    if log:
        baris = log.splitlines()
        print("\nCommit Anda pada hari itu:")
        for i, ln in enumerate(baris, 1):
            print(f"  {i}. {ln}")
        pilih = input("Nomor commit sebagai bukti (pisahkan koma, kosong = tidak ada): ").strip()
        idx = [int(x) for x in re.findall(r"\d+", pilih)]
        bukti = ", ".join(baris[i - 1].split()[0] for i in idx if 1 <= i <= len(baris))
    extra = input("Bukti lain (tautan PR, foto, tanda tangan) bila ada: ").strip()
    bukti = ", ".join(x for x in (bukti, extra) if x)
    p["entri"].append({"tanggal": tgl.isoformat(), "waktu": waktu, "kegiatan": kegiatan, "hasil": hasil,
                       "kendala": kendala, "bukti": bukti,
                       "ditulis_pada": datetime.now().isoformat(timespec="minutes"), "menyusul": menyusul})
    p["entri"].sort(key=lambda e: e["tanggal"])
    print(f"\nTersimpan di {simpan(p)}")


def lihat() -> None:
    p = profil()
    for i, e in enumerate(p["entri"], 1):
        print(f"{i}. {e['tanggal']} {e['waktu']} | {e['kegiatan']}" + ("  [diisi menyusul]" if e["menyusul"] else ""))


def buat() -> None:
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt

    p = profil()
    d = Document()
    s = d.sections[0]
    s.orientation = WD_ORIENT.LANDSCAPE
    s.page_width, s.page_height = s.page_height, s.page_width
    s.left_margin = s.right_margin = Cm(1.8)
    s.top_margin = s.bottom_margin = Cm(2)
    st = d.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(11)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    for txt, size, bold in (("JURNAL KERJA HARIAN", 16, True),
                            ("SiPeKa Lab - UAS Sistem Informasi Semester 5 - Kelompok 1", 11, False)):
        para = d.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = para.add_run(txt)
        r.bold, r.font.size = bold, Pt(size)
    d.add_paragraph(f"Nama: {p['nama']}    NIM: {p['nim']}    Peran: {p['peran']}")
    head = ["No", "Hari, tanggal", "Waktu", "Kegiatan yang dikerjakan", "Hasil atau keluaran",
            "Kendala dan cara mengatasi", "Bukti"]
    w = [1, 3, 2, 7, 5, 5.5, 2.5]
    t = d.add_table(rows=1, cols=7)
    t.style = "Table Grid"
    t.autofit = False
    for i, h in enumerate(head):
        c = t.rows[0].cells[i]
        c.text = ""
        c.paragraphs[0].add_run(h).bold = True
    for n, e in enumerate(p["entri"], 1):
        tgl = datetime.strptime(e["tanggal"], "%Y-%m-%d").date()
        ket = f"{HARI[tgl.weekday()]}, {e['tanggal']}" + (" (diisi menyusul)" if e["menyusul"] else "")
        vals = [str(n), ket, e["waktu"], e["kegiatan"], e["hasil"], e["kendala"] or "-", e["bukti"] or "-"]
        cs = t.add_row().cells
        for i, v in enumerate(vals):
            cs[i].text = v
    for row in t.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for i, c in enumerate(row.cells):
            c.width = Cm(w[i])
            for para in c.paragraphs:
                para.paragraph_format.space_after = Pt(2)
                for r in para.runs:
                    r.font.size = Pt(10)
    out = DIR / f"{p['slug']}.docx"
    d.save(out)
    print(f"Dibuat: {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("perintah", choices=["tambah", "lihat", "buat"])
    ap.add_argument("--tanggal", help="YYYY-MM-DD (hanya untuk entri terlambat)")
    a = ap.parse_args()
    {"tambah": lambda: tambah(a.tanggal), "lihat": lihat, "buat": buat}[a.perintah]()
