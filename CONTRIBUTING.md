# Cara Berkontribusi

## Alur kerja

1. Ambil kode terbaru: `git checkout main && git pull`.
2. Buat branch dari `main` dengan awalan sesuai jenis kerja: `fitur/wp-engine`, `fitur/input-penilaian`, `perbaikan/validasi-bobot`, `docs/erd`.
3. Kerjakan dalam langkah kecil. Commit sering (satu perubahan logis per commit).
4. Jalankan tes dan lint sebelum push (lihat README).
5. Push branch, buka Pull Request ke `main`, minta satu anggota lain meninjau, lalu gabungkan.

## Pesan commit

Format: `jenis(lingkup): ringkasan singkat dalam bahasa Indonesia`

| Jenis | Dipakai untuk |
|---|---|
| `feat` | fitur baru |
| `fix` | perbaikan bug |
| `docs` | dokumen |
| `test` | tes |
| `refactor` | merapikan kode tanpa mengubah perilaku |
| `chore` | konfigurasi, dependensi |

Contoh: `feat(wp): hitung vektor S dan V`, `feat(master): CRUD kriteria`, `docs: perbarui ERD`.

## Aturan tim

- Setiap anggota commit dari akun GitHub dan komputernya sendiri. Atur identitas: `git config --global user.name "Nama"` dan `git config --global user.email "email-github"`.
- Jangan mengubah tanggal commit (`--date`, rebase untuk memalsukan waktu). Riwayat commit adalah bukti proses kerja.
- Jangan commit `.env`, kata sandi, atau berkas `*.db`.
- Satu orang satu wilayah (lihat `docs/PEMBAGIAN_TUGAS.md`) agar tidak bentrok. Mau mengubah berkas milik orang lain: bicarakan dulu.
- Setiap pemakaian AI dicatat di `docs/AI_DISCLOSURE.md` saat itu juga.
