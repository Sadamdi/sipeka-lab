# Skenario UAT - Bagian Narendra

Diuji pada 13 Desember 2026 setelah merge PR #2, melalui API live https://sipeka-lab.vercel.app/api.

| ID | Skenario | Langkah | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|---|
| UAT-NRF-01 | Mode pengguna menampilkan skala dan probabilitas | 1. Masuk dengan akun yang berhak mengakses Mode Pengguna.<br>2. Pilih model yang tersedia.<br>3. Periksa pilihan nilai untuk setiap kriteria, lalu pilih nilainya.<br>4. Jalankan prediksi. | Setiap pilihan nilai 1-5 disertai deskripsi skala kriterianya. Setelah prediksi, label prioritas dan probabilitas setiap kelas tampil sebagai batang. | Prediksi dengan model Backpropagation (random_state 109) pada input C1=3, C2=3, C3=5, C4=5, C5=1 menghasilkan label "tinggi" dengan probabilitas tinggi 99,37%, sedang 0,63%, rendah 0,00%. Deskripsi skala tampil pada tiap pilihan nilai. | Sesuai |
| UAT-NRF-02 | Riwayat prediksi dibatasi sesuai peran | 1. Masuk sebagai admin, lalu buka Riwayat Prediksi.<br>2. Ulangi sebagai pimpinan.<br>3. Masuk sebagai penilai, lalu coba buka alamat Riwayat Prediksi secara langsung. | Admin dan pimpinan dapat membuka halaman riwayat dan melihat prediksi yang tercatat. Penilai tidak melihat menu dan tidak dapat membuka halaman riwayat. | Admin membuka GET /prediksi/log dan menerima 2 catatan prediksi. Pimpinan juga menerima daftar yang sama. Akun penilai menerima tolakan HTTP 403 dengan pesan "Peran tidak berhak untuk aksi ini" (kode PERAN_TIDAK_BERHAK). | Sesuai |
