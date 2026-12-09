"""Titik masuk FastAPI. Router baru didaftarkan di create_app()."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import auth, health, kelola, model, scan, spk
from app.core.config import get_settings
from app.db.migrasi import tambah_kolom_scan
from app.db.session import Base, engine
from app.models import spk as _spk  # noqa: F401  (daftarkan tabel)


def create_app() -> FastAPI:
    s = get_settings()
    Base.metadata.create_all(engine)  # sementara; ganti Alembic saat model lengkap
    tambah_kolom_scan(engine)
    app = FastAPI(title=s.app_name, version="0.1.0", docs_url="/docs")
    app.add_middleware(CORSMiddleware, allow_origins=s.cors_list, allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])
    app.include_router(health.router, prefix="/api")
    app.include_router(scan.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(spk.router, prefix="/api")
    app.include_router(kelola.router, prefix="/api")
    app.include_router(model.router, prefix="/api")

    @app.exception_handler(StarletteHTTPException)
    async def galat_seragam(_, exc: StarletteHTTPException) -> JSONResponse:
        d = exc.detail
        isi = d if isinstance(d, dict) else {"detail": d, "kode": "GALAT"}
        return JSONResponse(isi, status_code=exc.status_code, headers=exc.headers)
    return app


app = create_app()
