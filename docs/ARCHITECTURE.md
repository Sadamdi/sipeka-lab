# Arsitektur

```
Browser (React) --/api--> FastAPI --> SQLAlchemy --> SQLite
                              |
                              +--> services/wp.py   (Weighted Product)
                              +--> ml/              (pelabelan, pelatihan, prediksi)
```

- **Frontend** hanya berbicara dengan backend lewat `/api`. Token login disimpan di `localStorage` dan dikirim sebagai `Authorization: Bearer`.
- **Backend** memisahkan lapisan: `api` (HTTP), `schemas` (validasi), `services` (logika), `models` (tabel), `ml` (model prediksi).
- **Peran** (RBAC): admin, penilai, pimpinan. Hak akses diperiksa di backend, bukan hanya disembunyikan di tampilan.
- **Rancangan data**: lihat `design/erd.png`. Tabel `skala_penilaian` dipisah dari tabel `penilaian`.

## Rumus Weighted Product

- Bobot ternormalisasi: `Wj = wj / sum(w)`
- Vektor S: `Si = prod(Xij ^ Wj)`; pangkat positif untuk benefit, negatif untuk cost
- Vektor V: `Vi = Si / sum(Sj)`; peringkat dari V terbesar
