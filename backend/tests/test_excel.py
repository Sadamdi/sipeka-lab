import io

from openpyxl import Workbook, load_workbook
from test_spk import masuk


def siapkan(c):
    adm = masuk(c, "admin")
    pid = c.post("/api/periode", headers=adm, json={"nama": "Uji Excel"}).json()["id"]
    for i in range(3):
        r = c.post(
            "/api/unit",
            headers=adm,
            json={"kode_aset": f"PC-{i}", "nama": f"PC{i}", "lab": "Database"},
        )
        assert r.status_code == 201
    return adm, pid


def xlsx(
    baris, judul=("Kode aset", "Nama unit", "Lab", "C1", "C2", "C3", "C4", "C5"), sheet="Penilaian"
):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(list(judul))
    for b in baris:
        ws.append(list(b))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def unggah(c, pid, h, data, nama="n.xlsx"):
    return c.post(
        f"/api/periode/{pid}/impor-excel",
        headers=h,
        files={"berkas": (nama, data, "application/octet-stream")},
    )


def test_template_isi_unit_dan_petunjuk(c):
    adm, pid = siapkan(c)
    r = c.get(f"/api/periode/{pid}/template-penilaian", headers=adm)
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/vnd.openxml")
    wb = load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames == ["Penilaian", "Petunjuk"]
    ws = wb["Penilaian"]
    assert [x.value for x in ws[1]] == [
        "Kode aset",
        "Nama unit",
        "Lab",
        "C1",
        "C2",
        "C3",
        "C4",
        "C5",
    ]
    assert sorted(ws.cell(row=i, column=1).value for i in range(2, 5)) == ["PC-0", "PC-1", "PC-2"]
    assert ws.data_validations.dataValidation and ws.freeze_panes == "D2"


def test_impor_berhasil_lalu_idempoten(c):
    adm, pid = siapkan(c)
    data = xlsx(
        [("PC-0", "", "", 3, "4", 5.0, None, 1), ("PC-1", "", "", 2, 2, 2, 2, 2), ("", "", "")]
    )
    r = unggah(c, pid, adm, data)
    assert r.status_code == 200 and r.json() == {
        "baru": 9,
        "diubah": 0,
        "tidak_berubah": 0,
        "unit": 2,
    }
    r = unggah(c, pid, adm, xlsx([("PC-0", "", "", 5, 4, 5, None, 1)]))
    assert r.json() == {"baru": 0, "diubah": 1, "tidak_berubah": 3, "unit": 1}
    uid = {u["kode_aset"]: u["id"] for u in c.get("/api/unit", headers=adm).json()["data"]}
    n = c.get(f"/api/periode/{pid}/penilaian", headers=adm, params={"unit_id": uid["PC-0"]}).json()[
        0
    ]["nilai"]
    assert n == {"C1": 5, "C2": 4, "C3": 5, "C5": 1}


def test_impor_semua_atau_tidak_sama_sekali(c):
    adm, pid = siapkan(c)
    r = unggah(
        c,
        pid,
        adm,
        xlsx(
            [
                ("PC-0", "", "", 3, 3, 3, 3, 3),
                ("PC-9", "", "", 1, 1, 1, 1, 1),
                ("PC-1", "", "", 7, "x", 1.5, 1, 1),
            ]
        ),
    )
    assert r.status_code == 400 and r.json()["kode"] == "NILAI_TIDAK_VALID"
    assert "PC-9" in r.json()["detail"] and "baris 4" in r.json()["detail"]
    assert c.get(f"/api/periode/{pid}/penilaian", headers=adm).json() == []


def test_impor_berkas_salah_dan_hak_akses(c):
    adm, pid = siapkan(c)
    pen, pim = masuk(c, "penilai"), masuk(c, "pimpinan")
    assert unggah(c, pid, adm, b"bukan excel").json()["kode"] == "BERKAS_TIDAK_VALID"
    assert unggah(c, pid, adm, xlsx([], sheet="Lain")).json()["kode"] == "BERKAS_TIDAK_VALID"
    assert unggah(c, pid, adm, xlsx([], judul=("A", "B"))).json()["kode"] == "BERKAS_TIDAK_VALID"
    assert unggah(c, pid, pen, xlsx([("PC-0", "", "", 3, 3, 3, 3, 3)])).status_code == 200
    assert unggah(c, pid, pim, xlsx([])).status_code == 403
    assert c.get(f"/api/periode/{pid}/template-penilaian", headers=pim).status_code == 403
    assert c.get(f"/api/periode/{pid}/template-penilaian").status_code == 401
    c.post(f"/api/periode/{pid}/kunci", headers=adm)
    assert (
        unggah(c, pid, pen, xlsx([("PC-0", "", "", 1, 1, 1, 1, 1)])).json()["kode"]
        == "PERIODE_TERKUNCI"
    )


def test_impor_berkas_terlalu_besar(c):
    adm, pid = siapkan(c)
    assert unggah(c, pid, adm, b"0" * (2 * 1024 * 1024 + 5)).status_code == 413
