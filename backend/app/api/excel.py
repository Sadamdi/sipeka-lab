"""Template Excel penilaian dan impor nilai dari berkas Excel."""

import io
from datetime import datetime

from fastapi import APIRouter, Depends, UploadFile
from fastapi.responses import Response
from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import butuh_peran, galat
from app.api.spk import _tidak_ada
from app.db.session import get_db
from app.models.spk import Kriteria, Penilaian, Periode, SkalaPenilaian, Unit

router = APIRouter(tags=["excel"])
TULIS = butuh_peran("admin", "penilai")
MAKS_BYTE = 2 * 1024 * 1024
MAKS_BARIS = 2000
KOLOM_TETAP = ("Kode aset", "Nama unit", "Lab")
TEAL = "10302F"
KERTAS = "ECE8DE"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _kriteria(db: Session) -> list[Kriteria]:
    return list(db.scalars(select(Kriteria).where(Kriteria.aktif).order_by(Kriteria.kode)))


@router.get("/periode/{pid}/template-penilaian")
def template(pid: int, _=Depends(TULIS), db: Session = Depends(get_db)) -> Response:
    """Berkas Excel berisi unit aktif dan nilai yang sudah ada, siap diisi lalu diimpor kembali."""
    p = db.get(Periode, pid) or _tidak_ada()
    ks = _kriteria(db)
    unit = list(db.scalars(select(Unit).where(Unit.aktif).order_by(Unit.lab, Unit.nama)))
    ada = {
        (n.unit_id, n.kriteria_id): n.nilai
        for n in db.scalars(select(Penilaian).where(Penilaian.periode_id == pid))
    }
    wb = Workbook()
    ws = wb.active
    ws.title = "Penilaian"
    garis = Border(*(Side(style="thin", color="C4BDAC"),) * 4)
    ws.append([*KOLOM_TETAP, *[k.kode for k in ks]])
    for sel in ws[1]:
        sel.font = Font(bold=True, color="FFFFFF")
        sel.fill = PatternFill("solid", fgColor=TEAL)
        sel.alignment = Alignment(horizontal="center", vertical="center")
        sel.border = garis
    for sel, k in zip(ws[1][len(KOLOM_TETAP) :], ks, strict=True):
        sel.comment = Comment(
            f"{k.nama} ({k.jenis}, bobot {k.bobot:g}%). Isi bilangan bulat 1 sampai 5.", "SiPeKa"
        )
    for u in unit:
        ws.append([u.kode_aset, u.nama, u.lab, *[ada.get((u.id, k.id)) for k in ks]])
    akhir = max(ws.max_row, 2)
    for baris in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for i, sel in enumerate(baris):
            sel.border = garis
            if i < len(KOLOM_TETAP):
                sel.fill = PatternFill("solid", fgColor=KERTAS)
                sel.font = Font(color="4D483C")
            else:
                sel.alignment = Alignment(horizontal="center")
    if ks:
        dv = DataValidation(
            type="whole",
            operator="between",
            formula1="1",
            formula2="5",
            allow_blank=True,
            showErrorMessage=True,
            errorTitle="Nilai tidak valid",
            error="Isi bilangan bulat 1 sampai 5.",
            showInputMessage=True,
            promptTitle="Skala 1 sampai 5",
            prompt="Lihat sheet Petunjuk untuk arti tiap nilai.",
        )
        ws.add_data_validation(dv)
        dv.add(f"D2:{ws.cell(row=akhir, column=len(KOLOM_TETAP) + len(ks)).coordinate}")
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 24
    for kol, lebar in zip("ABC", (14, 30, 18), strict=True):
        ws.column_dimensions[kol].width = lebar
    for i in range(len(ks)):
        ws.column_dimensions[ws.cell(row=1, column=4 + i).column_letter].width = 9

    pt = wb.create_sheet("Petunjuk")
    pt.append(["Cara mengisi"])
    pt["A1"].font = Font(bold=True, size=13)
    for t in (
        f"Periode: {p.nama}",
        "1. Isi nilai 1 sampai 5 pada sheet Penilaian. Sel kosong dilewati.",
        "2. Jangan ubah kolom Kode aset, Nama unit, dan Lab. Kode aset dipakai mencocokkan unit.",
        "3. Jangan mengganti nama sheet Penilaian dan judul kolom C1 dan seterusnya.",
        "4. Simpan sebagai .xlsx, lalu unggah lewat tombol Impor dari Excel di Input Penilaian.",
        "5. Bila satu baris salah, tidak ada nilai yang disimpan. Perbaiki lalu unggah ulang.",
        f"Dibuat {datetime.now():%d-%m-%Y %H:%M}.",
    ):
        pt.append([t])
    pt.append([])
    pt.append(["Kode", "Kriteria", "Jenis", "Bobot (%)"])
    awal = pt.max_row
    for k in ks:
        pt.append([k.kode, k.nama, k.jenis, k.bobot])
    pt.append([])
    pt.append(["Kode", "Nilai", "Arti nilai"])
    awal2 = pt.max_row
    for k in ks:
        for s in db.scalars(
            select(SkalaPenilaian)
            .where(SkalaPenilaian.kriteria_id == k.id)
            .order_by(SkalaPenilaian.nilai)
        ):
            pt.append([k.kode, s.nilai, s.deskripsi])
    for r in (awal, awal2):
        for sel in pt[r]:
            if sel.value:
                sel.font = Font(bold=True, color="FFFFFF")
                sel.fill = PatternFill("solid", fgColor=TEAL)
    for kol, lebar in zip("ABCD", (10, 34, 70, 12), strict=True):
        pt.column_dimensions[kol].width = lebar
    buf = io.BytesIO()
    wb.save(buf)
    return Response(
        buf.getvalue(),
        media_type=XLSX,
        headers={
            "Content-Disposition": f'attachment; filename="template_penilaian_periode_{pid}.xlsx"'
        },
    )


def _nilai(v: object) -> int | None:
    """Sel kosong -> None. Bilangan bulat 1-5 (boleh 3, 3.0, "3") -> int. Lainnya -> ValueError."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, bool):
        raise ValueError("bukan angka")
    try:
        f = float(str(v).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"'{v}' bukan angka") from None
    if f != int(f) or not 1 <= int(f) <= 5:
        raise ValueError(f"{v} di luar bilangan bulat 1 sampai 5")
    return int(f)


@router.post("/periode/{pid}/impor-excel")
async def impor_excel(
    pid: int, berkas: UploadFile, user=Depends(TULIS), db: Session = Depends(get_db)
) -> dict:
    """Isi nilai penilaian dari berkas .xlsx. Semua atau tidak sama sekali."""
    p = db.get(Periode, pid) or _tidak_ada()
    if p.terkunci:
        raise galat(409, "PERIODE_TERKUNCI", "periode sudah dikunci")
    isi = await berkas.read(MAKS_BYTE + 1)
    if len(isi) > MAKS_BYTE:
        raise galat(413, "BERKAS_TERLALU_BESAR", "ukuran berkas maksimal 2 MB")
    try:
        wb = load_workbook(io.BytesIO(isi), read_only=True, data_only=True)
    except Exception:
        raise galat(400, "BERKAS_TIDAK_VALID", "berkas bukan Excel .xlsx yang valid") from None
    if "Penilaian" not in wb.sheetnames:
        raise galat(
            400, "BERKAS_TIDAK_VALID", "sheet 'Penilaian' tidak ditemukan; pakai template resmi"
        )
    baris = wb["Penilaian"].iter_rows(values_only=True)
    judul = next(baris, None) or ()
    kolom = {str(h).strip().lower(): i for i, h in enumerate(judul) if h is not None}
    if "kode aset" not in kolom:
        raise galat(
            400, "BERKAS_TIDAK_VALID", "kolom 'Kode aset' tidak ditemukan; pakai template resmi"
        )
    ks = {k.kode.lower(): k for k in _kriteria(db)}
    pakai = {kode: kolom[kode] for kode in ks if kode in kolom}
    if not pakai:
        raise galat(
            400, "BERKAS_TIDAK_VALID", "tidak ada kolom kriteria (C1, C2, ...) pada sheet Penilaian"
        )
    unit = {u.kode_aset: u for u in db.scalars(select(Unit).where(Unit.aktif))}
    ada = {
        (n.unit_id, n.kriteria_id): n
        for n in db.scalars(select(Penilaian).where(Penilaian.periode_id == pid))
    }
    masalah: list[str] = []
    rencana: list[tuple[Unit, Kriteria, int]] = []
    for no, r in enumerate(baris, start=2):
        if no - 1 > MAKS_BARIS:
            raise galat(400, "BERKAS_TERLALU_BESAR", f"maksimal {MAKS_BARIS} baris")
        kode = str(r[kolom["kode aset"]]).strip() if r[kolom["kode aset"]] is not None else ""
        if not kode:
            continue
        u = unit.get(kode)
        if not u:
            masalah.append(f"baris {no}: kode aset '{kode}' tidak ada di daftar unit")
            continue
        for kd, i in pakai.items():
            try:
                v = _nilai(r[i] if i < len(r) else None)
            except ValueError as e:
                masalah.append(f"baris {no}, {ks[kd].kode}: {e}")
                continue
            if v is not None:
                rencana.append((u, ks[kd], v))
    if masalah:
        tampil = "; ".join(masalah[:8]) + (
            f"; dan {len(masalah) - 8} lagi" if len(masalah) > 8 else ""
        )
        raise galat(
            400, "NILAI_TIDAK_VALID", f"{len(masalah)} masalah, tidak ada yang disimpan. {tampil}"
        )
    baru = diubah = sama = 0
    for u, k, v in rencana:
        b = ada.get((u.id, k.id))
        if b is None:
            db.add(
                Penilaian(
                    periode_id=pid,
                    unit_id=u.id,
                    kriteria_id=k.id,
                    nilai=v,
                    sumber="excel",
                    dinilai_oleh=user.id,
                )
            )
            baru += 1
        elif b.nilai != v:
            b.nilai, b.sumber, b.dinilai_oleh = v, "excel", user.id
            diubah += 1
        else:
            sama += 1
    db.commit()
    return {
        "baru": baru,
        "diubah": diubah,
        "tidak_berubah": sama,
        "unit": len({u.id for u, _, _ in rencana}),
    }
