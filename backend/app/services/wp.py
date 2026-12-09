"""Mesin Weighted Product: normalisasi bobot, vektor S, vektor V, dan peringkat."""
from dataclasses import dataclass

BENEFIT = "benefit"
COST = "cost"


@dataclass(frozen=True)
class Kriteria:
    kode: str
    bobot: float
    jenis: str = BENEFIT


@dataclass(frozen=True)
class HasilWP:
    id: str
    s: float
    v: float
    peringkat: int


def normalisasi_bobot(kriteria: list[Kriteria]) -> list[float]:
    total = sum(k.bobot for k in kriteria)
    if total <= 0:
        raise ValueError("jumlah bobot harus lebih dari 0")
    return [k.bobot / total for k in kriteria]


def hitung_wp(
    kriteria: list[Kriteria], alternatif: dict[str, list[float]]
) -> list[HasilWP]:
    """Si = prod(Xij ^ (+Wj benefit | -Wj cost)); Vi = Si / sum(S); peringkat dari V terbesar.

    Nilai yang sama berbagi peringkat yang sama (peringkat kompetisi: 1, 1, 3).
    """
    if not kriteria or not alternatif:
        raise ValueError("kriteria dan alternatif tidak boleh kosong")
    w = normalisasi_bobot(kriteria)
    s: dict[str, float] = {}
    for kode, nilai in alternatif.items():
        if len(nilai) != len(kriteria):
            raise ValueError(f"{kode}: jumlah nilai harus {len(kriteria)}")
        if any(x <= 0 for x in nilai):
            raise ValueError(f"{kode}: nilai kriteria harus lebih dari 0")
        hasil = 1.0
        for x, wj, k in zip(nilai, w, kriteria, strict=True):
            hasil *= x ** (wj if k.jenis == BENEFIT else -wj)
        s[kode] = hasil
    jumlah = sum(s.values())
    v = {kode: si / jumlah for kode, si in s.items()}
    urut = sorted(v.values(), reverse=True)
    return sorted(
        (
            HasilWP(kode, s[kode], v[kode], 1 + sum(1 for y in urut if y > v[kode] + 1e-12))
            for kode in v
        ),
        key=lambda h: (h.peringkat, h.id),
    )
