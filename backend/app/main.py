"""Titik masuk FastAPI. Router baru didaftarkan di create_app()."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, monitor, scan
from app.core.config import get_settings
from app.db.migrasi import tambah_kolom_monitor, tambah_kolom_scan
from app.db.session import Base, engine


def create_app() -> FastAPI:
    s = get_settings()
    Base.metadata.create_all(engine)  # sementara; ganti Alembic saat model lengkap
    tambah_kolom_scan(engine)
    tambah_kolom_monitor(engine)
    app = FastAPI(title=s.app_name, version="0.1.0", docs_url="/docs")
    app.add_middleware(CORSMiddleware, allow_origins=s.cors_list, allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])
    app.include_router(health.router, prefix="/api")
    app.include_router(scan.router, prefix="/api")
    app.include_router(monitor.router, prefix="/api")
    # TODO daftarkan router: auth, kriteria, skala, alternatif, periode,
    # penilaian, wp, prediksi, laporan
    return app


app = create_app()
