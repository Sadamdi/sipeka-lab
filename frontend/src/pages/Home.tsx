import { Link, useOutletContext } from 'react-router-dom'

import { Judul, KelasTag, Kosong, Memuat, Pesan } from '../components/ui'
import { type Periode, type Saya, useAmbil } from '../lib/data'

type Hasil = { data: { peringkat: number; unit_id: number; nama: string; lab: string; v: number; kelas: string }[] }

const LANGKAH: Record<Saya['peran'], { to: string; judul: string; isi: string }[]> = {
  admin: [
    { to: '/kriteria', judul: 'Cek kriteria dan bobot', isi: 'Total bobot harus 100%. Skala 1 sampai 5 tiap kriteria ada di halaman yang sama.' },
    { to: '/penilaian', judul: 'Isi atau koreksi nilai unit', isi: 'Nilai usulan dari pemindai bisa dikoreksi sebelum dihitung.' },
    { to: '/peringkat', judul: 'Hitung peringkat', isi: 'Tombol Hitung membuat vektor S, vektor V, peringkat, dan kelas prioritas.' },
  ],
  penilai: [
    { to: '/penilaian', judul: 'Isi nilai unit', isi: 'Pilih periode, lalu beri nilai 1 sampai 5 untuk tiap kriteria.' },
    { to: '/peringkat', judul: 'Hitung peringkat', isi: 'Setelah nilai lengkap, tekan Hitung untuk melihat urutan prioritas.' },
    { to: '/prediksi', judul: 'Coba mode pengguna', isi: 'Masukkan nilai kriteria satu unit, model memberi kelas prioritasnya.' },
  ],
  pimpinan: [
    { to: '/peringkat', judul: 'Lihat peringkat', isi: 'Saring per lab atau kelas, lalu unduh Excel atau cetak PDF.' },
    { to: '/model', judul: 'Periksa kualitas model', isi: 'Akurasi dan confusion matrix membandingkan Decision Tree dan backpropagation.' },
    { to: '/panduan', judul: 'Pahami cara membaca hasil', isi: 'Arti S, V, dan kelas prioritas dijelaskan dengan bahasa awam.' },
  ],
}

export default function Home() {
  const saya = useOutletContext<Saya>()
  const periode = useAmbil<Periode[]>('/periode')
  const terbaru = periode.data?.at(-1)
  const hasil = useAmbil<Hasil>(`/periode/${terbaru?.id}/hasil`, !!terbaru)
  const baris = hasil.data?.data ?? []
  const teratas = baris.slice(0, 5)
  const seri = baris.filter((b) => b.peringkat === 1).length
  const hitung = (k: string) => baris.filter((b) => b.kelas === k).length

  return (
    <section>
      <Judul teks={`Halo, ${saya.nama}`} catatan="Ringkasan unit yang paling perlu diperbaiki dan langkah berikutnya sesuai peranmu." />

      <div className="grid gap-8 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <div>
          <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-lg font-semibold">Antrean prioritas{terbaru ? `, ${terbaru.nama}` : ''}</h2>
            {!!baris.length && <Link to="/peringkat" className="text-sm font-medium text-brand-700 underline underline-offset-2">Lihat semua {baris.length} unit</Link>}
          </div>
          <Pesan galat={periode.error ?? hasil.error} />
          {(periode.isLoading || hasil.isLoading) && <Memuat />}
          {!periode.isLoading && !terbaru && <Kosong judul="Belum ada periode penilaian." langkah="Admin membuat periode lebih dulu di halaman Input Penilaian." />}
          {terbaru && !hasil.isLoading && !baris.length && !hasil.error && (
            <Kosong judul="Peringkat periode ini belum dihitung." langkah={<>Isi nilai unit di <Link to="/penilaian" className="underline">Input Penilaian</Link>, lalu tekan Hitung di <Link to="/peringkat" className="underline">Peringkat WP</Link>.</>} />
          )}
          {!!teratas.length && (
            <>
              <ol className="divide-y divide-slate-200 rounded-lg border border-slate-300 bg-white">
                {teratas.map((d) => (
                  <li key={d.unit_id} className="flex items-center gap-4 px-4 py-3">
                    <span className="angka w-8 text-2xl font-medium text-slate-900" aria-label={`Peringkat ${d.peringkat}`}>{d.peringkat}</span>
                    <div className="min-w-0 flex-1">
                      <div className="truncate font-medium">{d.nama}</div>
                      <div className="text-sm text-slate-600">{d.lab}</div>
                    </div>
                    <div className="text-right">
                      <KelasTag kelas={d.kelas} />
                      <div className="angka mt-1 text-xs text-slate-600">V {d.v.toFixed(4).replace('.', ',')}</div>
                    </div>
                  </li>
                ))}
              </ol>
              <p className="mt-3 text-sm text-slate-700">
                Dari {baris.length} unit: {hitung('tinggi')} prioritas tinggi, {hitung('sedang')} sedang, {hitung('rendah')} rendah.
              </p>
              {seri > 1 && (
                <p className="mt-1 text-sm text-slate-700">
                  Peringkat 1 berisi {seri} unit sekaligus: nilai kriterianya identik, jadi skor V-nya sama dan urutannya hanya mengikuti daftar.
                </p>
              )}
            </>
          )}
        </div>

        <div>
          <h2 className="mb-3 text-lg font-semibold">Langkah berikutnya</h2>
          <ol className="space-y-3">
            {LANGKAH[saya.peran].map((l, i) => (
              <li key={l.to}>
                <Link to={l.to} className="flex gap-3 rounded-lg border border-slate-300 bg-white p-3 transition-colors hover:border-brand-600 hover:bg-brand-50">
                  <span className="angka mt-0.5 text-slate-600">{i + 1}.</span>
                  <span>
                    <span className="block font-medium text-brand-700 underline underline-offset-2">{l.judul}</span>
                    <span className="block text-sm text-slate-700">{l.isi}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ol>
          <p className="mt-4 text-sm text-slate-700">
            Baru pertama kali memakai sistem ini? Baca <Link to="/panduan" className="font-medium text-brand-700 underline underline-offset-2">Panduan</Link>.
          </p>
        </div>
      </div>
    </section>
  )
}
