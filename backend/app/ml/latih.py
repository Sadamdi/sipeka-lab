"""Latih dan evaluasi Decision Tree dan Backpropagation (MLP) pada label hasil WP."""

import io

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

KELAS = ["rendah", "sedang", "tinggi"]
SPLIT = {"70:30": 0.30, "80:20": 0.20}


def _model(rs: int) -> dict:
    return {
        "Decision Tree": DecisionTreeClassifier(max_depth=5, random_state=rs),
        "Backpropagation": make_pipeline(
            StandardScaler(),
            MLPClassifier(
                hidden_layer_sizes=(8,),
                activation="logistic",
                solver="sgd",
                learning_rate_init=0.1,
                momentum=0.9,
                max_iter=2000,
                random_state=rs,
            ),
        ),
    }


def latih(x: np.ndarray, label: list[str], split: str, rs: int) -> list[dict]:
    y = np.array([KELAS.index(v) for v in label])
    jumlah = np.bincount(y, minlength=len(KELAS))
    if (jumlah < 2).any():
        raise ValueError("tiap kelas butuh minimal 2 data")
    xtr, xte, ytr, yte = train_test_split(x, y, test_size=SPLIT[split], random_state=rs, stratify=y)
    hasil = []
    for nama, m in _model(rs).items():
        p = m.fit(xtr, ytr).predict(xte)
        pr, rc, f1, _ = precision_recall_fscore_support(yte, p, labels=[0, 1, 2], zero_division=0)
        buf = io.BytesIO()
        joblib.dump(m, buf)
        hasil.append(
            {
                "nama": nama,
                "akurasi": float(accuracy_score(yte, p)),
                "berkas": buf.getvalue(),
                "metrik": {
                    "kelas": KELAS,
                    "confusion": confusion_matrix(yte, p, labels=[0, 1, 2]).tolist(),
                    "precision": pr.tolist(),
                    "recall": rc.tolist(),
                    "f1": f1.tolist(),
                    "n_latih": len(ytr),
                    "n_uji": len(yte),
                },
            }
        )
    return hasil


def prediksi(berkas: bytes, nilai: list[int]) -> tuple[str, dict[str, float]]:
    m = joblib.load(io.BytesIO(berkas))
    p = m.predict_proba(np.array([nilai], float))[0]
    prob = {KELAS[int(c)]: float(v) for c, v in zip(m.classes_, p, strict=True)}
    return max(prob, key=prob.get), prob
