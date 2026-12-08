"""Konfigurasi aplikasi dari variabel lingkungan (.env)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "SiPeKa Lab"
    env: str = "development"
    database_url: str = "sqlite:///./sipeka.db"
    secret_key: str = "dev-only-ganti-di-produksi"
    access_token_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173"
    ingest_token: str = ""
    admin_token: str = ""
    monitor_token: str = ""
    admin_user: str = "admin"
    admin_pw_bcrypt: str = ""  # hash bcrypt password dashboard; kosong = login token saja

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


def _bersih(v: str) -> str:
    """Buang spasi/CR/LF di ujung nilai .env.

    Tanpa ini, `MONITOR_TOKEN=abc<newline>` terbaca 49 karakter (bukan 48),
    sehingga perbandingan token di endpoint gagal dengan 401.
    """
    return v.strip().strip('"').strip("'").strip()


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    # normalisasi seluruh token/rahasia setelah dibaca pydantic
    for nama in ("ingest_token", "admin_token", "monitor_token", "admin_user",
                 "admin_pw_bcrypt", "secret_key", "database_url"):
        v = getattr(s, nama, None)
        if isinstance(v, str) and v:
            object.__setattr__(s, nama, _bersih(v))
    return s
