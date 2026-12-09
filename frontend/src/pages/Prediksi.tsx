import { useState } from 'react'

import { input, Judul, Pesan, Tombol, WARNA } from '../components/ui'
import { kirimJson } from '../lib/api'
import { type Kriteria, type Model, useAksi, useAmbil } from '../lib/data'

type Keluar = { label: string; probabilitas: Record<string, number> }

export default function Prediksi() {
  const models = useAmbil<Model[]>('/model').data ?? []
  const kriteria = useAmbil<Kriteria[]>('/kriteria').data ?? []
  const [dipilih, setDipilih] = useState<number>()
  const [nilai, setNilai] = useState<Record<string, number>>({})
  const model = models.find((m) => m.id === dipilih) ?? models[0]
  const prediksi = useAksi(() => kirimJson<Keluar>('POST', '/prediksi', { model_id: model.id, nilai: Object.fromEntries(model.kriteria.map((k) => [k, nilai[k]])) }))

  if (!model) return <section><Judul teks="Mode pengguna" /><p className="text-slate-600">Belum ada model terlatih.</p></section>
  return (
    <section className="max-w-xl">
      <Judul teks="Mode pengguna" />
      <p className="mb-4 text-sm text-slate-600">Isi kondisi komputer, sistem memperkirakan tingkat prioritas perbaikannya.</p>
      <label className="mb-3 block text-sm">Model
        <select className={`${input} mt-1 w-full`} value={model.id} onChange={(e) => { setDipilih(Number(e.target.value)); prediksi.reset() }}>
          {models.map((m) => <option key={m.id} value={m.id}>{m.model}, split {m.split}, akurasi {(m.akurasi * 100).toFixed(0)}%</option>)}
        </select>
      </label>
      {model.kriteria.map((k) => (
        <label key={k} className="mb-3 block text-sm">{kriteria.find((x) => x.kode === k)?.nama ?? k} (1 sampai 5)
          <select className={`${input} mt-1 w-full`} value={nilai[k] ?? ''} onChange={(e) => { setNilai({ ...nilai, [k]: Number(e.target.value) }); prediksi.reset() }}>
            <option value="" disabled>Pilih</option>
            {[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}
          </select>
        </label>
      ))}
      <Tombol disabled={model.kriteria.some((k) => !nilai[k]) || prediksi.isPending} onClick={() => prediksi.mutate()}>Prediksi</Tombol>
      <Pesan galat={prediksi.error} />
      {prediksi.data && (
        <div className="mt-4 rounded-lg border border-slate-200 bg-white p-4">
          <p>Prioritas perbaikan: <span className={`rounded px-2 py-0.5 font-semibold ${WARNA[prediksi.data.label]}`}>{prediksi.data.label}</span></p>
          <p className="mt-2 text-sm text-slate-600">{Object.entries(prediksi.data.probabilitas).map(([k, p]) => `${k} ${(p * 100).toFixed(0)}%`).join(' · ')}</p>
        </div>
      )}
    </section>
  )
}
