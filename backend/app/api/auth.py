"""Login berbasis peran."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import galat, pengguna_saat_ini
from app.core.security import buat_token, cocok_sandi
from app.db.session import get_db
from app.models.spk import Pengguna

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(isi: LoginIn, db: Session = Depends(get_db)) -> dict:
    user = db.scalar(select(Pengguna).where(Pengguna.username == isi.username))
    if not user or not user.aktif or not cocok_sandi(isi.password, user.password_hash):
        raise galat(401, "LOGIN_GAGAL", "Username atau kata sandi salah")
    return {
        "access_token": buat_token(user.id, user.peran),
        "token_type": "bearer",
        "peran": user.peran,
        "nama": user.nama,
    }


@router.get("/saya")
def saya(user: Pengguna = Depends(pengguna_saat_ini)) -> dict:
    return {"id": user.id, "username": user.username, "nama": user.nama, "peran": user.peran}


@router.post("/logout", status_code=204)
def logout(_: Pengguna = Depends(pengguna_saat_ini)) -> None:
    """Token tidak disimpan di server; klien membuangnya."""
