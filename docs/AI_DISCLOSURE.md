# Deklarasi Penggunaan AI

Isi satu baris setiap kali memakai AI, saat itu juga. Tulis jujur dan lengkap.

| Tanggal | Siapa | Alat | Tujuan | Contoh prompt | Bagian yang dipengaruhi |
|---|---|---|---|---|---|
| 2026-12-06 | Adam | Claude (asisten pemrograman) | Membuat draf diagram poin 3 dan kerangka repo; memeriksa kelengkapan dokumen poin 1 dan 2 | "buatkan diagram konteks, DFD level 1, ERD, use case sesuai ketentuan" | `docs/design/*`, struktur `backend/` dan `frontend/` |
| 2026-12-09 | Adam | Claude (asisten pemrograman) | Membuat pemindai komputer, dashboard Excel, ringkasan wawancara dari transkrip, jadwal lab dari foto, peringkat WP sementara, mesin WP (`services/wp.py`), skrip perbandingan model, draf PRD dan kontrak API | "lanjut pelatihan model backpropagation sama decision tree", "buatin prd dll dan api contract backend" | `tools/scan/*`, `UAS/Peringkat_SPK_WP_Sementara.xlsx`, `backend/app/services/wp.py`, `tools/model/*`, `docs/PRD.md`, `docs/API_CONTRACT.md` |
| 2026-12-13 | Yusuf | OpenCode (agen AI, model Hy4 flash Free) | Menambahkan panduan deskripsi skala 1-5 pada halaman input penilaian agar penilai tidak menebak | "tampilkan deskripsi skala 1-5 tiap kriteria dari GET /kriteria/{id}/skala saat menilai" | `frontend/src/pages/Penilaian.tsx` |
| 2026-12-13 | Yusuf | OpenCode (agen AI, model Hy4 flash Free) | Menambahkan ringkasan jumlah unit lengkap dan filter "belum lengkap" pada halaman penilaian | "tampilkan jumlah unit yang sudah dinilai lengkap dan tambah filter belum lengkap" | `frontend/src/pages/Penilaian.tsx` |
| 2026-12-13 | Yusuf | OpenCode (agen AI, model Hy4 flash Free) | Menambahkan tombol dan formulir ubah unit untuk admin memakai PATCH /unit/{id} | "tambah form ubah unit untuk admin, PATCH /unit/{id} sudah ada di backend" | `frontend/src/pages/Unit.tsx` |
| 2026-12-13 | Yusuf | OpenCode (agen AI, model Hy4 flash Free) | Menambahkan filter lab dan kelas serta tombol cetak PDF memakai window.print dan CSS cetak pada halaman peringkat | "filter per lab dan per kelas, tambah tombol cetak/simpan PDF dengan window.print dan CSS cetak" | `frontend/src/pages/Peringkat.tsx` |
| 2026-12-13 | Yusuf | OpenCode (agen AI, model Hy4 flash Free) | Menyiapkan kerangka tabel dua skenario UAT dengan langkah dan hasil diharapkan; kolom hasil aktual dikosongkan untuk diisi Yusuf | "siapkan 2 skenario UAT dalam tabel kosong: langkah dan hasil yang diharapkan, hasil aktual saya isi sendiri" | `docs/UAT_Yusuf.md` |
