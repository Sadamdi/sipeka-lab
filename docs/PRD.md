# PRD: SiPeKa Lab

Sistem Prioritas Perbaikan Komputer Laboratorium. Kelompok 1, UAS Sistem Informasi. Status: draf 9 Des 2026.

## 1. Latar belakang
Laboratorium Teknik Informatika UIN Maulana Malik Ibrahim Malang memiliki 5 lab praktikum (Multimedia, Programming, Database, Network, Intelligent System) dengan sekitar 20 PC per lab. Hasil wawancara dengan Ahmad Latif Qosim, M.Kom. (laboran), 9 Des 2026:
- Perawatan dilakukan tiap semester saat liburan; PC yang rusak langsung diganti.
- Kerusakan dan riwayat perbaikan tidak pernah dicatat.
- Bila dua PC rusak tetapi anggaran hanya satu, prioritas mengikuti penggunaan (yang paling sering dipakai lebih dulu), lalu dikoordinasikan ke kepala lab, kaprodi, dan fakultas.
- Tidak ada pemantauan kondisi PC secara langsung.

## 2. Tujuan
1. Memberi peringkat prioritas perbaikan unit komputer memakai Weighted Product (WP) yang transparan.
2. Memakai hasil WP sebagai data berlabel untuk model prediksi, sehingga pengguna cukup mengisi nilai kriteria tanpa bobot.
3. Mengganti pencatatan manual dengan data unit, penilaian, dan riwayat yang bisa dilacak.

Bukan tujuan: pemantauan PC secara langsung (sudah ada pemindai terpisah sebagai sumber usulan nilai), pengadaan, dan penganggaran.

## 3. Aktor dan peran
| Peran | Siapa | Hak |
|---|---|---|
| Admin | Laboran | Kelola pengguna, kriteria, bobot, skala, unit, periode; lihat semua |
| Penilai | Laboran/asisten | Isi dan ubah penilaian unit; jalankan perhitungan; mode pengguna |
| Pimpinan | Kepala lab/kaprodi | Lihat peringkat, hasil, evaluasi model; unduh laporan; tanpa ubah data |

## 4. Kebutuhan fungsional
| ID | Kebutuhan | Prioritas |
|---|---|---|
| F1 | Login berbasis peran (admin, penilai, pimpinan) dan logout | Wajib |
| F2 | CRUD kriteria (kode, nama, jenis benefit/cost, bobot) dengan total bobot 100% | Wajib |
| F3 | CRUD skala penilaian per kriteria (tabel terpisah dari penilaian) | Wajib |
| F4 | CRUD unit komputer/alternatif (kode aset, lab, spesifikasi, tahun pengadaan) | Wajib |
| F5 | Input penilaian C1 sampai C5 per unit per periode, dengan usulan dari pemindai | Wajib |
| F6 | Hitung WP: bobot ternormalisasi, vektor S, vektor V, peringkat | Wajib |
| F7 | Ekspor laporan peringkat (Excel/PDF) | Wajib |
| F8 | Pelabelan hasil WP menjadi kelas prioritas dan pelatihan dua model (Decision Tree, backpropagation) pada split 70:30 dan 80:20 | Wajib |
| F9 | Mode pengguna: input nilai kriteria, keluar label prediksi | Wajib |
| F10 | Evaluasi model: confusion matrix, akurasi, precision, recall, F1 per kelas | Wajib |
| F11 | Ubah satu bobot atau tambah satu kriteria tanpa mengubah kode | Wajib (demo 10 menit) |
| F12 | Impor hasil pindai komputer sebagai usulan nilai | Opsional |

## 5. Kebutuhan non-fungsional
| ID | Aspek | Target |
|---|---|---|
| N1 | Keamanan | Kata sandi di-hash (bcrypt), token JWT berumur pendek, hak akses diperiksa di server, token ingest pindai terpisah dari token admin |
| N2 | Kinerja | Hitung WP untuk 100 unit di bawah 1 detik; halaman utama di bawah 2 detik pada jaringan kampus |
| N3 | Ketersediaan | Dipakai jam kerja dan masa persiapan semester; cadangan basis data harian; hosting kampus atau VPS |
| N4 | Kemudahan pakai | Antarmuka bahasa Indonesia; pengguna non-teknis menyelesaikan input satu unit dalam di bawah 2 menit; mode pengguna tanpa istilah teknis |

## 6. Data dan kriteria
5 kriteria: C1 Kerusakan (benefit), C2 Dampak praktikum (benefit), C3 Frekuensi penggunaan (benefit), C4 Usia (benefit), C5 Biaya perbaikan (cost). Skala 1-5 per kriteria, lihat `UAS/Poin2_Kriteria_Skala_Bobot_REVISI.docx`.
Bobot resmi: 30/25/25/10/10, ditetapkan kelompok berdasarkan hasil wawancara (narasumber menekankan frekuensi pakai dan dampak praktikum, tanpa menyebut angka). Alternatif: minimal 60 unit hasil pindai.

## 7. Alur utama
1. Admin menyiapkan kriteria, bobot, skala, dan unit.
2. Penilai mengisi atau mengonfirmasi nilai tiap unit untuk satu periode.
3. Sistem menghitung S, V, peringkat; hasil diberi kelas tinggi/sedang/rendah.
4. Pimpinan melihat peringkat dan mengunduh laporan.
5. Model dilatih dari data berlabel; pengguna memakai mode pengguna untuk prediksi cepat.

## 8. Metrik keberhasilan
- Hasil WP di sistem sama dengan hitungan tangan 3 unit (selisih di bawah 0,0001).
- Model: akurasi dan F1 per kelas dilaporkan untuk dua split dan dua model.
- Kesesuaian dengan keputusan manual narasumber pada minimal 10 unit (belum terkumpul).

## 9. Risiko
| Risiko | Dampak | Penanganan |
|---|---|---|
| Bobot ditetapkan kelompok, bukan angka dari narasumber | Penilaian subjektif | Jelaskan dasarnya dari wawancara; bandingkan dengan penilaian manual narasumber |
| Nilai C2-C4 sama dalam satu lab | Banyak seri, model hanya mempelajari rumus | Isi C1 dan C2 per unit oleh laboran |
| Data estimasi bukan data riil | Melanggar syarat data organik | Pisahkan kolom Sumber, jangan dilatih, deklarasikan |
| Alamat tunnel sementara | API pindai tidak terjangkau | Gunakan domain tetap saat hosting final |

## 10. Rencana
| Tahap | Isi | Pemilik |
|---|---|---|
| 1 | Analisis kebutuhan, bobot, data 60 unit | Yusuf |
| 2 | Kriteria final, pelabelan, model, mode pengguna | Narendra |
| 3 | Backend, RBAC, mesin WP, API | Adam |
| 4 | UAT, laporan, demo | Bersama |
