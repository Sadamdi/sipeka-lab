import { Link } from 'react-router-dom'

import { Rumus } from '../components/Rumus'
import { Judul } from '../components/ui'

const ALUR = [
  { to: '/kriteria', judul: 'Kriteria dan Skala', isi: 'Tentukan apa yang dinilai (kerusakan, dampak praktikum, pemakaian, usia, biaya) dan seberapa penting tiap hal itu (bobot).' },
  { to: '/unit', judul: 'Unit Komputer', isi: 'Daftar komputer yang dinilai. Data awalnya berasal dari pemindai komputer laboratorium.' },
  { to: '/penilaian', judul: 'Input Penilaian', isi: 'Beri nilai 1 sampai 5 untuk tiap kriteria pada tiap unit, per periode. Nilai usulan dari pemindai boleh dikoreksi.' },
  { to: '/peringkat', judul: 'Peringkat WP', isi: 'Tekan Hitung. Sistem mengurutkan unit dari yang paling perlu diperbaiki, lalu mengelompokkannya ke kelas tinggi, sedang, rendah.' },
  { to: '/model', judul: 'Model dan Evaluasi', isi: 'Hasil peringkat dipakai melatih dua model prediksi. Halaman ini menunjukkan seberapa akurat keduanya.' },
  { to: '/prediksi', judul: 'Mode Pengguna', isi: 'Masukkan nilai kriteria satu unit tanpa mengisi bobot. Model langsung memberi kelas prioritasnya.' },
]

const ISTILAH = [
  ['Bobot', 'Tingkat kepentingan sebuah kriteria. Total semua bobot 100%. Kriteria yang bobotnya besar lebih menentukan urutan.'],
  ['Benefit dan cost', 'Benefit: makin besar nilainya makin perlu diperbaiki (kerusakan, dampak, pemakaian, usia). Cost: makin besar nilainya makin tidak menguntungkan (biaya perbaikan), sehingga nilai besar menurunkan prioritas.'],
  ['Vektor S', 'Skor mentah satu unit: nilai tiap kriteria dipangkatkan bobotnya, lalu semuanya dikalikan. Pangkat dari kriteria cost bernilai negatif.'],
  ['Vektor V', 'Skor S satu unit dibagi jumlah skor S semua unit. Jumlah seluruh V sama dengan 1. Makin besar V, makin tinggi prioritas.'],
  ['Peringkat', 'Urutan unit dari V terbesar ke terkecil. Peringkat 1 adalah unit yang didahulukan.'],
  ['Kelas prioritas', 'Semua V diurutkan lalu dibagi tiga: sepertiga teratas kelas tinggi, sepertiga tengah sedang, sepertiga terbawah rendah.'],
  ['Prediksi', 'Model (Decision Tree atau backpropagation) belajar dari kelas hasil WP. Pengguna cukup mengisi nilai kriteria, tanpa bobot.'],
]

export default function Panduan() {
  return (
    <section>
      <Judul teks="Panduan" catatan="Urutan kerja dan arti istilah di SiPeKa Lab, ditulis untuk pengguna yang belum pernah memakai metode Weighted Product." />

      <h2 className="mb-3 text-lg font-semibold">Urutan kerja</h2>
      <ol className="mb-10 grid gap-3 md:grid-cols-2">
        {ALUR.map((a, i) => (
          <li key={a.to}>
            <Link to={a.to} className="flex h-full gap-3 rounded-lg border border-slate-300 bg-white p-4 transition-colors hover:border-brand-600 hover:bg-brand-50">
              <span className="angka text-2xl font-medium text-slate-500">{i + 1}</span>
              <span>
                <span className="block font-medium text-brand-700 underline underline-offset-2">{a.judul}</span>
                <span className="mt-1 block text-sm text-slate-700">{a.isi}</span>
              </span>
            </Link>
          </li>
        ))}
      </ol>

      <h2 className="mb-3 text-lg font-semibold">Mengapa sebuah unit mendapat nilai tertentu</h2>
      <div className="mb-10 max-w-3xl space-y-3 text-slate-800">
        <p>
          Nilai V tiap unit berasal dari rumus yang bisa dihitung ulang dengan kalkulator. Buka Peringkat WP, tekan Rincian pada baris
          sebuah unit, dan sistem menampilkan pangkat dan hasil kalinya: S = C1<sup>w1</sup> × C2<sup>w2</sup> × ... × C5<sup>w5</sup>. V
          didapat dari S unit itu dibagi jumlah S seluruh unit.
        </p>
        <p>
          Karena itu dua unit dengan nilai kriteria yang sama pasti punya V yang sama dan peringkat yang berdekatan. Perbedaan kecil
          pada kriteria berbobot besar lebih berpengaruh daripada perbedaan besar pada kriteria berbobot kecil.
        </p>
      </div>

      <h2 className="mb-3 text-lg font-semibold">Rumus yang dipakai</h2>
      <div className="mb-10 max-w-3xl">
        <p className="text-sm text-slate-700">
          Rumus dirender sebagai LaTeX. Klik Salin LaTeX, atau blok rumus lalu Ctrl+C, untuk menempelkannya ke Word (persamaan LaTeX), Overleaf, atau catatan lain.
        </p>
        <Rumus judul="1. Bobot ternormalisasi (bj = bobot kriteria j dalam persen)" tex={String.raw`w_j = \dfrac{b_j}{\sum_{k=1}^{n} b_k}`} />
        <Rumus judul="2. Vektor S unit i (xij = nilai unit i pada kriteria j; tanda minus untuk cost)" tex={String.raw`S_i = \prod_{j=1}^{n} x_{ij}^{\pm w_j}`} />
        <Rumus judul="3. Vektor V unit i" tex={String.raw`V_i = \dfrac{S_i}{\sum_{k=1}^{m} S_k}`} />
        <Rumus
          judul="4. Kelas prioritas (Q adalah kuantil dari seluruh nilai V)"
          tex={String.raw`\text{kelas}_i = \begin{cases} \text{tinggi} & V_i \ge Q_{2/3} \\ \text{sedang} & Q_{1/3} \le V_i < Q_{2/3} \\ \text{rendah} & V_i < Q_{1/3} \end{cases}`}
        />
      </div>

      <h2 className="mb-3 text-lg font-semibold">Istilah</h2>
      <dl className="max-w-3xl divide-y divide-slate-200 rounded-lg border border-slate-300 bg-white">
        {ISTILAH.map(([k, v]) => (
          <div key={k} className="grid gap-1 px-4 py-3 sm:grid-cols-[10rem_1fr] sm:gap-4">
            <dt className="font-medium">{k}</dt>
            <dd className="text-sm text-slate-700">{v}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}
