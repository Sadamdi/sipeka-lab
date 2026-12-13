# UAT Bagian Yusuf Mahaputra Mukti

Lingkup: input penilaian (panduan skala, kemajuan, filter) dan laporan peringkat (filter, cetak PDF), serta ubah unit oleh admin.

Kolom **Hasil aktual** sengaja dikosongkan dan diisi sendiri oleh Yusuf saat menguji. Tulis `Sesuai` / `Tidak sesuai` plus catatan singkat bila perlu.

| No | Skenario | Langkah | Hasil yang diharapkan | Hasil aktual |
|---|---|---|---|---|
| 1 | Penilai mengisi nilai dengan panduan skala dan melihat kemajuan | 1. Masuk sebagai **penilai**, buka **Input Penilaian**, pilih periode.<br>2. Buka panel **Panduan skala penilaian**; cocokkan deskripsi angka 3 pada C1 dengan yang ada di halaman Kriteria dan Skala.<br>3. Arahkan kursor ke angka 4 pada salah satu kolom; bandingkan tooltip dengan panel.<br>4. Isi kelima kriteria pada satu unit yang belum lengkap.<br>5. Perhatikan ringkasan jumlah unit lengkap, lalu pilih filter **Belum lengkap**. | Panel menampilkan lima deskripsi untuk tiap kriteria. Tooltip angka sesuai deskripsi panel. Ringkasan bertambah satu unit setelah kelima kriteria terisi. Unit yang sudah lengkap tidak muncul lagi pada filter **Belum lengkap**. |  |
| 2 | Admin mengubah unit, lalu pimpinan menyaring dan mencetak peringkat | 1. Masuk sebagai **admin**, buka **Unit Komputer**, klik **Ubah** pada satu unit, ubah spesifikasinya, lalu **Simpan perubahan**.<br>2. Buka **Peringkat WP**, klik **Hitung** bila perlu.<br>3. Pilih filter **Lab** tertentu dan filter **Kelas** tertentu; amati baris yang tersisa.<br>4. Klik **Cetak / Simpan PDF**, lalu pada dialog browser pilih **Simpan sebagai PDF**.<br>5. Keluar, masuk sebagai **pimpinan**, buka **Peringkat WP**. | Perubahan unit tersimpan, muncul di tabel, dan pesan sukses tampil. Tabel peringkat hanya berisi baris sesuai filter. Hasil cetak berisi judul periode dan tabel, tanpa menu/tombol/filter. Pimpinan dapat melihat dan mencetak, tetapi tombol **Hitung** dan tombol **Ubah** tidak tersedia. |  |
