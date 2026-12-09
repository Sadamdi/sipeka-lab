# Kontrak API SiPeKa Lab (v1)

Dasar: `/api`. Format JSON UTF-8, kecuali yang disebut. Autentikasi `Authorization: Bearer <token>`.
Status: sudah diimplementasi (9 Des 2026): Autentikasi, Kriteria dan bobot, Unit (daftar dan tambah), Periode, Penilaian (isi dan daftar), Hitung WP, Hasil, dan Pindai. Belum: Pengguna (CRUD lewat API; pakai `python -m app.db.seed pengguna`), Skala, impor unit, usulan, laporan, Model, Prediksi.

## Konvensi
- Waktu ISO 8601 UTC. Angka desimal memakai titik.
- Kesalahan seragam: `{"detail": "pesan", "kode": "KODE_GALAT"}`.
- Peran: `admin`, `penilai`, `pimpinan`. Tabel hak ada di bagian akhir.
- Daftar mendukung `?halaman=1&ukuran=50`; respons `{"data": [...], "total": 100, "halaman": 1}`.

| Status | Arti |
|---|---|
| 400 | Masukan tidak valid (`NILAI_TIDAK_VALID`, `BOBOT_BUKAN_100`) |
| 401 | Tidak login atau token kedaluwarsa |
| 403 | Peran tidak berhak |
| 404 | Data tidak ada |
| 409 | Bentrok (`KODE_SUDAH_ADA`, `PERIODE_TERKUNCI`) |

## Autentikasi
| Metode | Jalur | Isi | Respons |
|---|---|---|---|
| POST | `/auth/login` | `{"username","password"}` | `{"access_token","token_type":"bearer","peran","nama"}` |
| GET | `/auth/saya` | | `{"id","username","nama","peran"}` |
| POST | `/auth/logout` | | `204` |

## Pengguna (admin)
| Metode | Jalur | Keterangan |
|---|---|---|
| GET/POST | `/pengguna` | Daftar; buat `{"username","nama","password","peran"}` |
| PATCH/DELETE | `/pengguna/{id}` | Ubah nama/peran/sandi; nonaktifkan |

## Kriteria dan bobot
Objek: `{"id":1,"kode":"C1","nama":"Tingkat Kerusakan","jenis":"benefit","bobot":30.0,"aktif":true}`
| Metode | Jalur | Peran | Keterangan |
|---|---|---|---|
| GET | `/kriteria` | semua | Daftar |
| POST | `/kriteria` | admin | Tambah kriteria (maks 6) |
| PATCH | `/kriteria/{id}` | admin | Ubah nama, jenis, bobot |
| DELETE | `/kriteria/{id}` | admin | Hapus bila belum dipakai penilaian |
| GET | `/kriteria/bobot` | semua | `{"total":100.0,"valid":true,"bobot":[{"kode":"C1","bobot":30,"normal":0.3}]}` |
| PUT | `/kriteria/bobot` | admin | `[{"kode":"C1","bobot":30}, ...]`; total harus 100, kalau tidak `400 BOBOT_BUKAN_100` |

## Skala penilaian (tabel terpisah)
Objek: `{"id":1,"kriteria_id":1,"nilai":3,"deskripsi":"Beberapa fungsi tidak normal","batas_bawah":null,"batas_atas":null}`
| Metode | Jalur | Peran |
|---|---|---|
| GET | `/kriteria/{id}/skala` | semua |
| PUT | `/kriteria/{id}/skala` (ganti 5 tingkat sekaligus) | admin |

## Unit (alternatif)
Objek: `{"id":7,"kode_aset":"PMN-0007","nama":"LABNETWORK05","lab":"Network","merek":"HP","model":"Pavilion TP01","spesifikasi":"i7-10700F, 16 GB, SSD 512","tahun_pengadaan":2021,"aktif":true}`
| Metode | Jalur | Peran |
|---|---|---|
| GET | `/unit?lab=&q=` | semua |
| POST | `/unit` | admin, penilai |
| PATCH/DELETE | `/unit/{id}` | admin |
| POST | `/unit/impor` (multipart `berkas` CSV/XLSX) | admin; respons `{"dibuat":60,"dilewati":0}` |

## Periode penilaian
| Metode | Jalur | Peran | Keterangan |
|---|---|---|---|
| GET | `/periode` | semua | |
| POST | `/periode` | admin | `{"nama":"Ganjil 2026/2027","mulai":"2026-09-01","selesai":"2027-01-31"}` |
| POST | `/periode/{id}/kunci` | admin | Setelah dikunci, penilaian tidak bisa diubah (`409 PERIODE_TERKUNCI`) |

## Penilaian
Objek: `{"id":1,"periode_id":1,"unit_id":7,"nilai":{"C1":3,"C2":3,"C3":4,"C4":3,"C5":1},"sumber":"manual|pindai","dinilai_oleh":2,"diubah":"2026-12-09T10:00:00Z"}`
Nilai harus bilangan bulat 1-5 sesuai skala; selain itu `400 NILAI_TIDAK_VALID`.
| Metode | Jalur | Peran |
|---|---|---|
| GET | `/periode/{id}/penilaian?unit_id=` | semua |
| PUT | `/periode/{id}/penilaian/{unit_id}` | admin, penilai |
| GET | `/periode/{id}/usulan/{unit_id}` | penilai: usulan C1, C3, C4, C5 dari data pindai |

## Hasil WP
| Metode | Jalur | Peran | Keterangan |
|---|---|---|---|
| POST | `/periode/{id}/hitung` | admin, penilai | Hitung dan simpan; `409` bila ada unit belum dinilai penuh |
| GET | `/periode/{id}/hasil` | semua | Peringkat |
| GET | `/periode/{id}/hasil/{unit_id}` | semua | Rincian perhitungan |
| GET | `/periode/{id}/laporan?format=xlsx|pdf` | admin, pimpinan | Unduh berkas |

Respons `/hasil`:
```json
{"periode_id":1,"bobot":{"C1":0.3,"C2":0.25,"C3":0.25,"C4":0.1,"C5":0.1},
 "data":[{"peringkat":1,"unit_id":7,"nama":"LABNETWORK05","s":2.69,"v":0.0104,"kelas":"tinggi"}]}
```
Rumus: `Wj = wj/sum(w)`; `Si = prod(Xij^(+Wj benefit | -Wj cost))`; `Vi = Si/sum(Sj)`; seri berbagi peringkat. Kelas dari sepertiga nilai V.

## Model prediksi
| Metode | Jalur | Peran | Keterangan |
|---|---|---|---|
| POST | `/model/latih` | admin | `{"periode_id":1,"split":"80:20","random_state":109}`; melatih Decision Tree dan backpropagation |
| GET | `/model` | semua | Daftar model dan metrik |
| GET | `/model/{id}/evaluasi` | semua | Confusion matrix, akurasi, precision/recall/F1 per kelas |
| POST | `/prediksi` | semua | `{"model_id":1,"nilai":{"C1":3,"C2":3,"C3":4,"C4":3,"C5":1}}` menghasilkan `{"label":"tinggi","probabilitas":{"rendah":0.05,"sedang":0.15,"tinggi":0.8}}`; disimpan ke log prediksi |
| GET | `/prediksi/log` | admin, pimpinan | Riwayat prediksi |

Respons `/model/{id}/evaluasi`:
```json
{"model":"Decision Tree","split":"80:20","random_state":109,"akurasi":0.83,
 "kelas":["rendah","sedang","tinggi"],"confusion":[[2,2,0],[0,2,0],[0,0,6]],
 "precision":[1.0,0.5,1.0],"recall":[0.5,1.0,1.0],"f1":[0.67,0.67,1.0]}
```

## Pindai komputer (sudah berjalan)
Dipakai skrip `SCAN_*.bat` di PC lab, bukan oleh frontend.
| Metode | Jalur | Auth | Keterangan |
|---|---|---|---|
| POST | `/scan` | `token` = token ingest (form-urlencoded) | Simpan atau perbarui hasil pindai. Respons `{"status":"baru|diperbarui","id":2}`. Kolom: lihat `backend/app/models/scan.py` (FIELDS) plus `srum_semua_app`, `srum_harian`, `srum_harian_app`, `srum_per_jam` |
| GET | `/scan.csv` `/scan_app.csv` `/scan_harian.csv` `/scan_app_harian.csv` `/scan_jam.csv` | `token` = token admin (query) | Unduh CSV |
| GET | `/health` | tanpa | `{"status":"ok"}` |

## Hak akses
| Sumber daya | admin | penilai | pimpinan |
|---|---|---|---|
| Pengguna | CRUD | | |
| Kriteria, bobot, skala | CRUD | lihat | lihat |
| Unit | CRUD | tambah, lihat | lihat |
| Periode | CRUD, kunci | lihat | lihat |
| Penilaian | CRUD | CRUD (periode terbuka) | lihat |
| Hitung WP | ya | ya | lihat |
| Laporan | ya | | ya |
| Latih model | ya | | lihat |
| Prediksi | ya | ya | ya |

## Catatan perubahan satu bobot atau satu kriteria (demo)
Menambah kriteria hanya `POST /kriteria` + `PUT /kriteria/{id}/skala` + `PUT /kriteria/bobot` + isi penilaian baru. Mesin WP membaca kriteria dari basis data, jadi tidak ada kode yang diubah.
