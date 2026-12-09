"""Hash kata sandi (bcrypt) dan token JWT."""

from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from app.core.config import get_settings

ALGO = "HS256"


def hash_sandi(sandi: str) -> str:
    return bcrypt.hashpw(sandi.encode()[:72], bcrypt.gensalt()).decode()


def cocok_sandi(sandi: str, hash_: str) -> bool:
    try:
        return bcrypt.checkpw(sandi.encode()[:72], hash_.encode())
    except ValueError:
        return False


def buat_token(user_id: int, peran: str) -> str:
    s = get_settings()
    habis = datetime.now(timezone.utc) + timedelta(minutes=s.access_token_expire_minutes)  # noqa: UP017
    return jwt.encode({"sub": str(user_id), "peran": peran, "exp": habis}, s.secret_key, ALGO)


def baca_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, get_settings().secret_key, algorithms=[ALGO])
    except JWTError:
        return None
