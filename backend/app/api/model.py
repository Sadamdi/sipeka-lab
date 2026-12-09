"""Latih model, evaluasi, dan mode pengguna (prediksi label)."""

import json

import numpy as np
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import butuh_peran, galat, pengguna_saat_ini
from app.api.spk import _tidak_ada
from app.db.session import get_db
from app.ml.latih import SPLIT, latih, prediksi
from app.models.spk import HasilWP, Kriteria, LogPrediksi, ModelPrediksi, Penilaian

router = APIRouter(tags=["model"])
ADMIN = butuh_peran("admin")
LOG = butuh_peran("admin", "pimpinan")


class LatihIn(BaseModel):
    periode_id: int
    split: str = "80:20"
    random_state: int = Field(default=42, ge=0, le=999999)


class PrediksiIn(BaseModel):
    model_id: int
    nilai: dict[str, int]


def _ringkas(m: ModelPrediksi) -> dict:
    d = json.loads(m.metrik)
    return {
        "id": m.id,
        "periode_id": m.periode_id,
        "model": m.nama,
        "split": m.split,
        "random_state": m.random_state,
        "akurasi": m.akurasi,
        **d,
    }


@router.post("/model/latih", status_code=201)
def latih_model(isi: LatihIn, _=Depends(ADMIN), db: Session = Depends(get_db)) -> list[dict]:
    if isi.split not in SPLIT:
        raise galat(400, "NILAI_TIDAK_VALID", "split harus 70:30 atau 80:20")
    ks = list(db.scalars(select(Kriteria).where(Kriteria.aktif).order_by(Kriteria.kode)))
    label = {
        h.unit_id: h.kelas
        for h in db.scalars(select(HasilWP).where(HasilWP.periode_id == isi.periode_id))
    }
    if not label:
        raise galat(409, "BELUM_DIHITUNG", "hitung WP dulu; kelas WP dipakai sebagai label")
    nilai = {
        (n.unit_id, n.kriteria_id): n.nilai
        for n in db.scalars(select(Penilaian).where(Penilaian.periode_id == isi.periode_id))
    }
    unit = sorted(u for u in label if all((u, k.id) in nilai for k in ks))
    x = np.array([[nilai[(u, k.id)] for k in ks] for u in unit], float)
    try:
        hasil = latih(x, [label[u] for u in unit], isi.split, isi.random_state)
    except ValueError as e:
        raise galat(409, "DATA_KURANG", str(e)) from e
    keluar = []
    for h in hasil:
        h["metrik"]["kriteria"] = [k.kode for k in ks]
        m = ModelPrediksi(
            periode_id=isi.periode_id,
            nama=h["nama"],
            split=isi.split,
            random_state=isi.random_state,
            akurasi=h["akurasi"],
            metrik=json.dumps(h["metrik"]),
            berkas=h["berkas"],
        )
        db.add(m)
        db.flush()
        keluar.append(_ringkas(m))
    db.commit()
    return keluar


@router.get("/model")
def daftar_model(_=Depends(pengguna_saat_ini), db: Session = Depends(get_db)) -> list[dict]:
    return [
        _ringkas(m) for m in db.scalars(select(ModelPrediksi).order_by(ModelPrediksi.id.desc()))
    ]


@router.get("/model/{mid}/evaluasi")
def evaluasi(mid: int, _=Depends(pengguna_saat_ini), db: Session = Depends(get_db)) -> dict:
    return _ringkas(db.get(ModelPrediksi, mid) or _tidak_ada())


@router.post("/prediksi")
def mode_pengguna(
    isi: PrediksiIn, user=Depends(pengguna_saat_ini), db: Session = Depends(get_db)
) -> dict:
    m = db.get(ModelPrediksi, isi.model_id) or _tidak_ada()
    kode = json.loads(m.metrik)["kriteria"]
    if set(isi.nilai) != set(kode) or not all(1 <= v <= 5 for v in isi.nilai.values()):
        raise galat(400, "NILAI_TIDAK_VALID", f"isi tepat {', '.join(kode)} dengan nilai 1-5")
    label, prob = prediksi(m.berkas, [isi.nilai[k] for k in kode])
    db.add(
        LogPrediksi(model_id=m.id, pengguna_id=user.id, nilai=json.dumps(isi.nilai), label=label)
    )
    db.commit()
    return {"label": label, "probabilitas": prob, "model": m.nama}


@router.get("/prediksi/log")
def log(_=Depends(LOG), db: Session = Depends(get_db)) -> list[dict]:
    q = select(LogPrediksi).order_by(LogPrediksi.id.desc()).limit(200)
    return [
        {
            "id": r.id,
            "model_id": r.model_id,
            "nilai": json.loads(r.nilai),
            "label": r.label,
            "waktu": r.waktu,
        }
        for r in db.scalars(q)
    ]
