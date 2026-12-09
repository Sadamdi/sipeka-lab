"""Dependency autentikasi dan pemeriksaan peran."""

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.core.security import baca_token
from app.db.session import get_db
from app.models.spk import Pengguna


def galat(status: int, kode: str, pesan: str) -> HTTPException:
    return HTTPException(status, detail={"detail": pesan, "kode": kode})


def pengguna_saat_ini(
    authorization: str = Header(default=""), db: Session = Depends(get_db)
) -> Pengguna:
    skema, _, token = authorization.partition(" ")
    data = baca_token(token) if skema.lower() == "bearer" else None
    user = db.get(Pengguna, int(data["sub"])) if data else None
    if not user or not user.aktif:
        raise galat(401, "TIDAK_LOGIN", "Belum login atau token tidak berlaku")
    return user


def butuh_peran(*peran: str):
    def cek(user: Pengguna = Depends(pengguna_saat_ini)) -> Pengguna:
        if user.peran not in peran:
            raise galat(403, "PERAN_TIDAK_BERHAK", "Peran tidak berhak untuk aksi ini")
        return user

    return cek
