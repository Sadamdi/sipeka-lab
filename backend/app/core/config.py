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

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    # buang spasi/CR/LF di ujung token .env agar perbandingan token tidak gagal
    for nama in ("ingest_token", "admin_token"):
        v = getattr(s, nama, None)
        if isinstance(v, str) and v:
            object.__setattr__(s, nama, v.strip().strip('"').strip("'"))
    return s
