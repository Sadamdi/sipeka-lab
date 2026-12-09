"""Pemetaan nama komputer ke lab dan nilai tingkat-lab (wawancara dan jadwal Ganjil 2026/27)."""

SKOR_LAB = {  # (C2, C3, C4)
    "Multimedia": (3, 5, 5),
    "Database": (3, 5, 5),
    "Intelligent System": (3, 5, 5),
    "Programming": (3, 4, 5),
    "Network": (3, 4, 3),
}
KUOTA_AI_KE_INTELLIGENT = 13  # PC "LAB-AI" tidak jelas labnya; asumsi tim


def lab_dari_nama(nama: str, hitung_ai: list[int]) -> str:
    n = nama.upper()
    if n.startswith("DATABASE"):
        return "Database"
    if "NETWORK" in n:
        return "Network"
    if "MULTIMEDIA" in n or "MUTLIMEDIA" in n:
        return "Multimedia"
    if n.startswith("PROGRAMMING"):
        return "Programming"
    if n.startswith("LABINT"):
        return "Intelligent System"
    hitung_ai[0] += 1
    return "Intelligent System" if hitung_ai[0] <= KUOTA_AI_KE_INTELLIGENT else "Programming"
