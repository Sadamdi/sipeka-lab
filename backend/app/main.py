"""Titik masuk FastAPI. Router baru didaftarkan di create_app()."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import auth, excel, health, kelola, model, scan, spk
from app.core.config import get_settings
from app.db.migrasi import tambah_kolom_scan
from app.db.session import Base, engine
from app.models import spk as _spk  # noqa: F401  (daftarkan tabel)

STATIS = Path(__file__).resolve().parents[1] / "static"  # hasil `npm run build` frontend


def sajikan_frontend(app: FastAPI, folder: Path) -> None:
    """Berkas statis apa adanya; alamat lain dikembalikan ke index.html (SPA)."""

    @app.get("/{jalur:path}", include_in_schema=False)
    def halaman(jalur: str) -> FileResponse:
        if jalur == "api" or jalur.startswith("api/"):
            raise HTTPException(404, "tidak ada")
        berkas = (folder / jalur).resolve()
        if berkas.is_relative_to(folder.resolve()) and berkas.is_file():
            return FileResponse(berkas)
        return FileResponse(folder / "index.html", headers={"Cache-Control": "no-cache"})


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
    app.include_router(excel.router, prefix="/api")
    app.include_router(model.router, prefix="/api")

    @app.exception_handler(StarletteHTTPException)
    async def galat_seragam(_, exc: StarletteHTTPException) -> JSONResponse:
        d = exc.detail
        isi = d if isinstance(d, dict) else {"detail": d, "kode": "GALAT"}
        return JSONResponse(isi, status_code=exc.status_code, headers=exc.headers)
    if (STATIS / "index.html").is_file():
        sajikan_frontend(app, STATIS)
    return app


app = create_app()
