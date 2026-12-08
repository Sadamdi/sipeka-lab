from app.services.usulan_scan import usulan


def test_usulan_dari_data_pindai():
    d = {"disk": "HDD 465GB Warning", "tanggal_bios": "20190101", "jam_nyala_minggu": "12",
         "crash_30_hari": "1", "sisa_c_gb": "50", "jaringan": "ya"}
    tahun, gejala, c1, c3, c4 = usulan(d, 2026)
    assert (tahun, c1, c3, c4) == (2019, 4, 4, 4)
    assert "disk bermasalah" in gejala


def test_data_kosong_tidak_dikarang():
    assert usulan({}, 2026) == ["", "tidak terdeteksi", 1, "", ""]
