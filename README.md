# SiPeKa Lab

**Sistem Pendukung Keputusan Prioritas Perbaikan Komputer Laboratorium** berbasis web. Memeringkat unit komputer dengan metode *Weighted Product* (WP), lalu melatih model prediksi (backpropagation dan pohon keputusan) agar kelas prioritas unit baru dapat diprediksi.

Tugas UAS Sistem Informasi, Semester 5, UIN Maulana Malik Ibrahim Malang. **Kelompok 1:** Sulthan Adam Rahmadi, Yusuf Mahaputra, Narendra Rafi Firdousi.

## Teknologi

| Bagian | Teknologi |
|---|---|
| `frontend/` | React 19, TypeScript, Vite, Tailwind CSS v4, React Router, TanStack Query |
| `backend/` | Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, scikit-learn, openpyxl |
| Database | SQLite (pengembangan), dapat dipindah ke PostgreSQL atau MySQL |
| Mutu | pytest, ruff, oxlint, GitHub Actions |

## Menjalankan

Backend (terminal 1):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
copy .env.example .env
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Isi awal (sekali saja): kriteria, skala, lalu akun admin (kata sandi ditanyakan, minimal 8 karakter).

```powershell
.venv\Scripts\python -m app.db.seed kriteria
.venv\Scripts\python -m app.db.seed pengguna admin "Nama Admin" admin
```

Dokumentasi API otomatis: http://localhost:8000/docs

Frontend (terminal 2):

```powershell
cd frontend
npm install
npm run dev
```

Aplikasi: http://localhost:5173 (permintaan `/api` diteruskan ke backend).

Tes dan lint:

```powershell
cd backend; .venv\Scripts\python -m pytest; .venv\Scripts\python -m ruff check .
cd ..\frontend; npm run build; npm run lint
```

## Struktur

```
sipeka-lab/
├── backend/app/
│   ├── api/        # router FastAPI (satu berkas per sumber daya)
│   ├── core/       # konfigurasi, keamanan
│   ├── db/         # sesi database dan migrasi
│   ├── models/     # model tabel (dari ERD)
│   ├── schemas/    # skema Pydantic
│   ├── services/   # logika bisnis, termasuk mesin WP
│   └── ml/         # pelabelan, pelatihan, prediksi
├── frontend/src/   # pages, components, lib, hooks
└── docs/           # rancangan sistem, panduan, deklarasi AI
```

Rancangan sistem (diagram konteks, DFD level 1, ERD 3NF, use case) ada di [docs/design](docs/design). Berkas `.drawio` dapat dibuka dan diedit di https://app.diagrams.net.

## Pembagian tugas

Lihat [docs/PEMBAGIAN_TUGAS.md](docs/PEMBAGIAN_TUGAS.md). Cara berkontribusi: [CONTRIBUTING.md](CONTRIBUTING.md). Penggunaan AI wajib dideklarasikan di [docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md).
