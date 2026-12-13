import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'

import { usePeriode } from '../components/PilihPeriode'
import { input, Judul, Pesan, Tombol } from '../components/ui'
import { kirimJson } from '../lib/api'
import { type Model, type Saya, useAksi, useAmbil } from '../lib/data'

const PERBANDINGAN = [
  { nama: 'Decision Tree', split: '70:30' },
  { nama: 'Backpropagation', split: '70:30' },
  { nama: 'Decision Tree', split: '80:20' },
  { nama: 'Backpropagation', split: '80:20' },
]

function rataRata(nilai: number[]) {
  return nilai.length ? nilai.reduce((jumlah, angka) => jumlah + angka, 0) / nilai.length : 0
}

export default function HalamanModel() {
  const admin = useOutletContext<Saya>().peran === 'admin'
  const { periode, pilih } = usePeriode()
  const [split, setSplit] = useState('80:20')
  const [rs, setRs] = useState('42')
  const { data = [], error } = useAmbil<Model[]>('/model')
  const latih = useAksi(() => kirimJson('POST', '/model/latih', { periode_id: periode!.id, split, random_state: Number(rs) }))

  return (
    <section>
      <Judul teks="Model dan evaluasi">
        {admin && <>
          {pilih}
          <select aria-label="Split" className={input} value={split} onChange={(e) => setSplit(e.target.value)}><option>70:30</option><option>80:20</option></select>
          <input aria-label="random_state" type="number" min={0} className={`${input} w-28`} value={rs} onChange={(e) => setRs(e.target.value)} />
          <Tombol disabled={!periode || latih.isPending} onClick={() => latih.mutate()}>{latih.isPending ? 'Melatih...' : 'Latih'}</Tombol>
        </>}
      </Judul>
      <Pesan galat={error ?? latih.error} />
      <p className="mb-4 text-sm text-slate-600">Label latih berasal dari kelas hasil WP, jadi akurasi menunjukkan seberapa baik model meniru rumus WP, bukan ketepatan terhadap kondisi nyata.</p>
      <div className="mb-6 overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full text-left text-sm [&_td]:border-t [&_td]:border-slate-100 [&_td]:px-3 [&_td]:py-2 [&_th]:px-3 [&_th]:py-2">
          <caption className="p-3 text-left text-slate-600">Precision, recall, dan F1 adalah rata-rata makro dari skor tiga kelas.</caption>
          <thead className="bg-slate-50 text-slate-600">
            <tr><th>Model</th><th>Split</th><th>Akurasi</th><th>Precision</th><th>Recall</th><th>F1</th></tr>
          </thead>
          <tbody>
            {PERBANDINGAN.map(({ nama, split }) => {
              const m = data.find((item) => item.model === nama && item.split === split)
              return (
                <tr key={`${nama}-${split}`}>
                  <td className="font-medium">{nama}</td><td>{split}</td>
                  {m ? (
                    <>
                      <td>{(m.akurasi * 100).toFixed(1)}%</td>
                      <td>{(rataRata(m.precision) * 100).toFixed(1)}%</td>
                      <td>{(rataRata(m.recall) * 100).toFixed(1)}%</td>
                      <td>{(rataRata(m.f1) * 100).toFixed(1)}%</td>
                    </>
                  ) : <td colSpan={4} className="text-slate-500">Belum dilatih</td>}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        {data.map((m) => (
          <article key={m.id} className="overflow-x-auto rounded-lg border border-slate-200 bg-white p-4 text-sm">
            <h2 className="font-semibold">{m.model} (split {m.split}, random_state {m.random_state})</h2>
            <p className="mb-2">Akurasi {(m.akurasi * 100).toFixed(1)}% · {m.n_latih} latih, {m.n_uji} uji</p>
            <table className="w-full text-left [&_td]:border-t [&_td]:border-slate-100 [&_td]:py-1 [&_td]:pr-3 [&_th]:pr-3">
              <thead><tr><th>Aktual / prediksi</th>{m.kelas.map((k) => <th key={k}>{k}</th>)}<th>Precision</th><th>Recall</th><th>F1</th></tr></thead>
              <tbody>
                {m.kelas.map((k, i) => (
                  <tr key={k}>
                    <td className="font-medium">{k}</td>
                    {m.confusion[i].map((n, j) => (
                      <td key={j} aria-label={`${n}, ${i === j ? 'benar' : 'salah'}`}
                        className={i === j ? 'bg-emerald-100 font-semibold text-emerald-900' : ''}>
                        {n}{i === j && <span className="sr-only"> (benar)</span>}
                      </td>
                    ))}
                    <td>{m.precision[i].toFixed(2)}</td><td>{m.recall[i].toFixed(2)}</td><td>{m.f1[i].toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-2 text-xs text-slate-500">Sel diagonal berwarna hijau menunjukkan prediksi benar.</p>
          </article>
        ))}
      </div>
      {!data.length && <p className="text-slate-600">Belum ada model. Hitung peringkat dulu, lalu latih.</p>}
    </section>
  )
}
