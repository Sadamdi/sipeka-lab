# Backend SiPeKa Lab

FastAPI + SQLAlchemy 2 + scikit-learn.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
copy .env.example .env
.venv\Scripts\python -m uvicorn app.main:app --reload   # http://localhost:8000/docs
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
```

Menambah sumber daya baru: buat model di `app/models/`, skema di `app/schemas/`, router di `app/api/`, lalu daftarkan di `app/main.py`.
