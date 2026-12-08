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


@lru_cache
def get_settings() -> Settings:
    return Settings()
