import pytest

from app.services.wp import COST, Kriteria, hitung_wp, normalisasi_bobot


def test_bobot_dinormalisasi():
    k = [Kriteria("C1", 2), Kriteria("C2", 3), Kriteria("C3", 5, COST)]
    assert normalisasi_bobot(k) == pytest.approx([0.2, 0.3, 0.5])


def test_contoh_tangan_tiga_alternatif():
    k = [Kriteria("C1", 50), Kriteria("C2", 50, COST)]
    hasil = {h.id: h for h in hitung_wp(k, {"A": [4, 1], "B": [1, 4], "C": [4, 4]})}
    assert hasil["A"].s == pytest.approx(4 ** 0.5 * 1)
    assert hasil["B"].s == pytest.approx(1 * 4 ** -0.5)
    assert hasil["C"].s == pytest.approx(1.0)
    assert sum(h.v for h in hasil.values()) == pytest.approx(1.0)
    assert [hasil[i].peringkat for i in "ABC"] == [1, 3, 2]


def test_nilai_sama_berbagi_peringkat():
    k = [Kriteria("C1", 1)]
    hasil = hitung_wp(k, {"A": [3], "B": [3], "C": [1]})
    assert [h.peringkat for h in hasil] == [1, 1, 3]


def test_masukan_tidak_valid():
    k = [Kriteria("C1", 1)]
    with pytest.raises(ValueError):
        hitung_wp(k, {"A": [0]})
    with pytest.raises(ValueError):
        hitung_wp(k, {"A": [1, 2]})
