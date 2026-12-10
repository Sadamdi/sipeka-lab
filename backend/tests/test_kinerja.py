import random
import time

from app.services.wp import Kriteria, hitung_wp


def test_hitung_100_unit_di_bawah_1_detik():
    """Target N2 pada PRD."""
    acak = random.Random(1)
    kriteria = [Kriteria(f"C{i}", 20) for i in range(1, 6)]
    unit = {str(i): [acak.randint(1, 5) for _ in kriteria] for i in range(100)}
    mulai = time.perf_counter()
    assert len(hitung_wp(kriteria, unit)) == 100
    assert time.perf_counter() - mulai < 1
