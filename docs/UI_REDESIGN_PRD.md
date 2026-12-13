# PRD dan Plan: Redesign UI/UX SiPeKa Lab

Status: disetujui pengguna 14 Des 2026.

## 1. Masalah sekarang
- Tampilan bawaan scaffold: latar abu-abu muda, kartu putih, biru standar, tidak ada identitas. Dibuang tanpa arah = "sterile default".
- Navigasi satu daftar datar 9 baris, tanpa pengelompokan; di ponsel menu menjadi deretan tombol yang membungkus.
- Beranda hanya tiga kartu angka (jumlah unit, kriteria, model). Tidak menjawab "unit mana yang harus diperbaiki dulu".
- Pengguna awam tidak tahu urutan kerja (kriteria, unit, penilaian, hitung, peringkat, model, prediksi) dan arti S, V, kelas.
- Warna kelas prioritas dan pesan galat tersebar sebagai kelas Tailwind sembarang.

## 2. Tujuan
1. Identitas visual sendiri yang cocok untuk alat kerja laboran, bukan tema generik.
2. Beranda yang menjawab satu keputusan: unit mana yang diperbaiki lebih dulu (data nyata dari server).
3. Navigasi dikelompokkan menurut alur kerja, bisa dipakai di ponsel, keyboard, dan saat dicetak.
4. Halaman Panduan di dalam aplikasi: urutan kerja dan arti istilah (S, V, kelas, bobot) untuk pengguna awam.
5. Semua keadaan (kosong, memuat, galat) menyebut sebab dan langkah berikutnya.

Bukan tujuan: mengubah rumus WP, API, model, atau data. Logika dan rute tetap.

## 3. Design Read
Reading this as: alat kerja internal untuk laboran dan kepala lab, gaya "tiket servis aset" yang tenang dan padat informasi, dial ENERGY 1 / RHYTHM 2 / MOTION 1.

DESIGN.md ringkas (arah identitas):
| Keputusan | Pilihan | Alasan satu baris |
|---|---|---|
| Palet inti | kertas hangat (#f6f3ec), tinta teal gelap (#10302f), teks tinta | Mirip label inventaris dan kertas laporan; tidak biru-ungu bawaan. |
| Aksen tunggal | oranye sinyal (#c2410c) | Dipakai hanya untuk penanda prioritas tinggi dan penanda menu aktif, titik keputusan. |
| Warna status | merah tua / kuning tua / hijau tua | Kelas tinggi/sedang/rendah harus terbaca tanpa legenda; selalu disertai teks, bukan warna saja. |
| Font | IBM Plex Sans (isi), IBM Plex Mono (kode aset dan angka S/V) | Plex dirancang untuk antarmuka teknis dan data; mono dengan angka tabular membuat kolom angka lurus. Dipasang lokal (@fontsource), tanpa permintaan ke server pihak ketiga. |
| Radius | 3 px kontrol, 6 px panel, tanpa pil | Sudut kecil membedakan input dan panel; label aset berbentuk tag persegi. |
| Motif identitas | "tag aset": kode aset (PC-0041) selalu tampil mono dalam kotak bergaris, dan peringkat sebagai angka besar mono | Satu gestur yang berulang dan khas proyek ini. |
| Bayangan, kaca, glow | tidak dipakai | Tidak ada elevasi yang perlu ditandai; batas garis tipis cukup. |
| Tema | terang saja | Dipakai siang hari di ruang lab dan dicetak jadi laporan kertas; tema gelap tidak punya alasan pakai. |
| Gerak | hanya transisi hover/fokus 120 ms, hormati prefers-reduced-motion | Gerak tidak membantu keputusan di alat kerja. |

## 4. Ruang lingkup dan rencana kerja
1. Token desain (`index.css`): warna, font, radius, fokus, cursor pointer dasar, reduced-motion.
2. Komponen bersama (`ui.tsx`): Tombol (utama, sekunder, bahaya), kolom isian, Tabel (angka mono, header lengket), Judul halaman, Pesan, `KelasTag`, `KodeAset`, `KondisiKosong`, `Memuat`.
3. Shell (`Layout.tsx`): sidebar bergrup (Kerja, Analisis, Pengaturan), penanda aktif dengan bentuk dan berat huruf, tombol buka/tutup di ponsel (laci, Escape menutup, fokus kembali), skip link, tombol keluar, label peran.
4. Login: dua kolom (identitas + form) di layar lebar, satu kolom di ponsel; tanpa data karangan.
5. Beranda: antrean prioritas 5 teratas dari periode terbaru (data server), ringkasan jumlah per kelas, "langkah berikutnya" sesuai peran dengan tautan nyata.
6. Panduan (`/panduan`): alur kerja, arti istilah, cara membaca peringkat. Konten dari PRD dan laporan, tanpa angka karangan.
7. Halaman lain: otomatis ikut token baru; periksa tiap halaman di 412 px dan 1440 px.
8. Verifikasi: `npm run build`, `oxlint`, klik semua kontrol, cek konsol, cek kontras, cek keyboard.
9. Deploy ke VPS dengan cadangan `static` lama (bisa dipulihkan dengan satu perintah).

## 5. Kriteria selesai
- Build dan lint bersih; tidak ada galat konsol di tiap halaman.
- Semua tautan menu menuju rute yang ada (R-24); semua tombol berfungsi (R-26).
- Kontras teks minimal 4,5:1; fokus terlihat; semua kontrol bisa dioperasikan keyboard (R-25, R-32).
- Tidak ada horizontal overflow di 412 px (R-03).
- Tidak ada angka, nama, atau metrik karangan (R-17, R-38); keadaan kosong menjelaskan langkah berikutnya (R-27).
- Cetak peringkat (A4 landscape) tetap bersih.

## 6. Risiko
- Situs live dipakai untuk demo UAS: cadangan `static.sebelum_redesign` di VPS, pemulihan satu perintah.
- Kode logika tidak disentuh sehingga PR Yusuf dan Narendra tidak bentrok; perubahan di halaman mereka hanya kelas warna.
