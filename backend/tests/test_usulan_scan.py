from app.services.usulan_scan import usulan


def test_usulan_dari_data_pindai():
    d = {"disk": "HDD 465GB Warning", "tanggal_bios": "20190101", "jam_nyala_minggu": "12",
         "crash_30_hari": "1", "sisa_c_gb": "50", "jaringan": "ya"}
    tahun, gejala, c1, c3, c4, biaya, c5, dasar, seumur = usulan(d, 2026)
    assert (tahun, c1, c3, c4) == (2019, 4, 4, 4)
    assert "disk bermasalah" in gejala


def test_data_kosong_tidak_dikarang():
    r = usulan({}, 2026)
    assert r[:5] == ["", "tidak terdeteksi", 1, "", ""]
    assert r[5] == 0 and r[6] == 1


def test_firmware_bawaan_bukan_kerusakan():
    assert usulan({"perangkat_error": "System Firmware"}, 2026)[2] == 1


def test_biaya_dari_harga_pasar_bila_ssd_rusak():
    r = usulan({"ssd_sehat_persen": "30"}, 2026)
    assert r[5] == 710000 and r[6] == 3 and "jasa" in r[7]


def test_mati_paksa_banyak_jadi_gejala_dan_pan_diabaikan():
    r = usulan({"disk_smart": "X [NVMe] sehat 97%, mati paksa 1086, peringatan 0",
                "perangkat_error": "Bluetooth Device (Personal Area Network)"}, 2026)
    assert "mati paksa 1086" in r[1] and r[2] == 3 and "Bluetooth" not in r[1]
