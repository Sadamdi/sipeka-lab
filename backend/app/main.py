"""Titik masuk FastAPI. Router baru didaftarkan di create_app()."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health
from app.core.config import get_settings


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title=s.app_name, version="0.1.0", docs_url="/docs")
    app.add_middleware(CORSMiddleware, allow_origins=s.cors_list, allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])
    app.include_router(health.router, prefix="/api")
    # TODO daftarkan router: auth, kriteria, skala, alternatif, periode,
    # penilaian, wp, prediksi, laporan
    return app


app = create_app()
