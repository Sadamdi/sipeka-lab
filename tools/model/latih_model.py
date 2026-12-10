"""Pelabelan WP dan perbandingan Decision Tree vs Backpropagation (MLP).

Pakai: python tools/model/latih_model.py <scan.csv> <folder_keluaran>
Hanya unit hasil pindai (tanpa baris estimasi). C2-C4 per lab dari jadwal dan tahun narasumber.
"""
import csv
import sys
import warnings
from pathlib import Path

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.services.wp import COST, Kriteria, hitung_wp  # noqa: E402

warnings.filterwarnings("ignore")
KELAS = ["rendah", "sedang", "tinggi"]
BOBOT = [30, 25, 25, 10, 10]  # bobot resmi kelompok
SKOR_LAB = {"Multimedia": (3, 5, 5), "Database": (3, 5, 5), "Intelligent System": (3, 5, 5),
            "Programming": (3, 4, 5), "Network": (3, 4, 3)}  # (C2, C3, C4) per lab


def lab_dari_host(n: str, ai_terpakai: list[int]) -> str:
    n = n.upper()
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
    ai_terpakai[0] += 1  # LAB-AI: 13 pertama ke Intelligent System, sisanya Programming
    return "Intelligent System" if ai_terpakai[0] <= 13 else "Programming"


def muat(csv_path: str) -> tuple[list[str], np.ndarray, np.ndarray]:
    rows = sorted(csv.DictReader(open(csv_path, encoding="utf-8")),
                  key=lambda x: (x["nama_komputer"], x["nomor_seri"]))
    ai = [0]
    ids, x = [], []
    for r in rows:
        if not (r["usul_c1"] and r["usul_c5"]):
            continue
        lab = lab_dari_host(r["nama_komputer"], ai)
        c2, c3, c4 = SKOR_LAB[lab]
        ids.append(f"{r['nama_komputer']}|{r['nomor_seri'].strip()}")
        x.append([int(r["usul_c1"]), c2, c3, c4, int(r["usul_c5"])])
    return ids, np.array(x, float), label_wp(ids, np.array(x, float))


def label_wp(ids: list[str], x: np.ndarray) -> np.ndarray:
    k = [Kriteria(f"C{i + 1}", BOBOT[i], COST if i == 4 else "benefit") for i in range(5)]
    hasil = {h.id: h for h in hitung_wp(k, {f"{i}#{n}": list(x[n]) for n, i in enumerate(ids)})}
    v = np.array([hasil[f"{i}#{n}"].v for n, i in enumerate(ids)])
    batas = np.quantile(v, [1 / 3, 2 / 3])
    return np.where(v >= batas[1] - 1e-12, 2, np.where(v >= batas[0] - 1e-12, 1, 0))


def evaluasi(model, xtr, xte, ytr, yte) -> dict:
    model.fit(xtr, ytr)
    p = model.predict(xte)
    pr, rc, f1, _ = precision_recall_fscore_support(yte, p, labels=[0, 1, 2], zero_division=0)
    return {"akurasi": accuracy_score(yte, p), "cm": confusion_matrix(yte, p, labels=[0, 1, 2]),
            "precision": pr, "recall": rc, "f1": f1}


def main(csv_path: str, keluar: str) -> None:
    ids, x, y = muat(csv_path)
    print(f"{len(ids)} unit; distribusi kelas {dict(zip(KELAS, np.bincount(y, minlength=3), strict=True))}")
    skenario = [("Kelompok", 42, 0.30), ("Kelompok", 42, 0.20), ("Adam (NIM 109)", 109, 0.20),
                ("Yusuf (NIM 253)", 253, 0.20), ("Narendra (NIM 237)", 237, 0.20)]
    wb = Workbook()
    ws = wb.active
    ws.title = "Ringkasan"
    ws.append(["Skenario", "Split", "random_state", "Model", "Akurasi", "Precision (rata2)",
               "Recall (rata2)", "F1 (rata2)"])
    detail = wb.create_sheet("Detail per kelas")
    detail.append(["Skenario", "Split", "random_state", "Model", "Kelas", "Precision", "Recall", "F1",
                   "Confusion (baris=aktual rendah/sedang/tinggi)"])
    for nama, rs, uji in skenario:
        split = f"{round((1 - uji) * 100)}:{round(uji * 100)}"
        xtr, xte, ytr, yte = train_test_split(x, y, test_size=uji, random_state=rs, stratify=y)
        sc = StandardScaler().fit(xtr)
        modelx = {
            "Decision Tree": (DecisionTreeClassifier(random_state=rs, max_depth=5), xtr, xte),
            "Backpropagation (MLP)": (MLPClassifier(hidden_layer_sizes=(8,), activation="logistic",
                                                    solver="sgd", learning_rate_init=0.1, momentum=0.9,
                                                    max_iter=2000, random_state=rs),
                                      sc.transform(xtr), sc.transform(xte)),
        }
        for mn, (m, a, b) in modelx.items():
            r = evaluasi(m, a, b, ytr, yte)
            ws.append([nama, split, rs, mn, round(r["akurasi"], 4), round(r["precision"].mean(), 4),
                       round(r["recall"].mean(), 4), round(r["f1"].mean(), 4)])
            for k, kn in enumerate(KELAS):
                detail.append([nama, split, rs, mn, kn, round(r["precision"][k], 4), round(r["recall"][k], 4),
                               round(r["f1"][k], 4), str(r["cm"].tolist())])
            print(nama, split, rs, mn, f"akurasi={r['akurasi']:.3f}", r["cm"].tolist())
    for sh in (ws, detail):
        for c in sh[1]:
            c.font = Font(bold=True)
        for col in "ABCDEFGHI":
            sh.column_dimensions[col].width = 22
    cat = wb.create_sheet("Catatan")
    for t in ["Data: unit hasil pindai saja (estimasi dikeluarkan). Label = kelas WP (sepertiga nilai V, bobot kelompok).",
              "Fitur C1-C5. C2-C4 bernilai sama dalam satu lab, jadi banyak baris identik; akurasi tinggi bisa karena kebocoran.",
              "Label berasal dari rumus WP atas fitur yang sama: model hanya mempelajari ulang rumus, bukan menilai kondisi nyata.",
              "Backpropagation = MLP (1 lapisan tersembunyi 8 neuron, sigmoid, SGD+momentum), fitur dibakukan."]:
        cat.append([t])
    cat.column_dimensions["A"].width = 130
    Path(keluar).mkdir(parents=True, exist_ok=True)
    wb.save(Path(keluar) / "Hasil_Model.xlsx")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
