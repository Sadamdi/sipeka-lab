import { useState } from 'react'
import { useQueries } from '@tanstack/react-query'

import { input, Judul, Pesan, Tombol, WARNA } from '../components/ui'
import { api, kirimJson } from '../lib/api'
import { type Kriteria, type Model, useAksi, useAmbil } from '../lib/data'

type Keluar = { label: string; probabilitas: Record<string, number> }
type Skala = { nilai: number; deskripsi: string }

const WARNA_BATANG: Record<string, string> = {
  rendah: 'bg-emerald-500',
  sedang: 'bg-amber-500',
  tinggi: 'bg-red-500',
}

export default function Prediksi() {
  const models = useAmbil<Model[]>('/model').data ?? []
  const kriteria = useAmbil<Kriteria[]>('/kriteria').data ?? []
  const [dipilih, setDipilih] = useState<number>()
  const [nilai, setNilai] = useState<Record<string, number>>({})
  const model = models.find((m) => m.id === dipilih) ?? models[0]
  const skala = useQueries({
    queries: model ? model.kriteria.map((kode) => {
      const item = kriteria.find((x) => x.kode === kode)
      const jalur = item ? `/kriteria/${item.id}/skala` : `/kriteria/${kode}/skala`
      return {
        queryKey: [jalur],
        queryFn: () => api<Skala[]>(jalur),
        enabled: !!item,
        retry: false,
      }
    }) : [],
  })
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
      <Pesan galat={skala.find((q) => q.error)?.error} />
      {model.kriteria.map((k, i) => (
        <label key={k} className="mb-3 block text-sm">{kriteria.find((x) => x.kode === k)?.nama ?? k} (1 sampai 5)
          <select className={`${input} mt-1 w-full`} value={nilai[k] ?? ''} disabled={!skala[i]?.isSuccess}
            onChange={(e) => { setNilai({ ...nilai, [k]: Number(e.target.value) }); prediksi.reset() }}>
            <option value="" disabled>{skala[i]?.isLoading ? 'Memuat deskripsi skala...' : 'Pilih'}</option>
            {[1, 2, 3, 4, 5].map((n) => {
              const deskripsi = skala[i]?.data?.find((s) => s.nilai === n)?.deskripsi
              return <option key={n} value={n}>{n} — {deskripsi || 'Deskripsi skala belum tersedia'}</option>
            })}
          </select>
        </label>
      ))}
      <Tombol disabled={model.kriteria.some((k) => !nilai[k]) || skala.some((q) => !q.isSuccess) || prediksi.isPending} onClick={() => prediksi.mutate()}>Prediksi</Tombol>
      <Pesan galat={prediksi.error} />
      {prediksi.data && (
        <div className="mt-4 rounded-lg border border-slate-200 bg-white p-4">
          <p>Prioritas perbaikan: <span className={`rounded px-2 py-0.5 font-semibold ${WARNA[prediksi.data.label]}`}>{prediksi.data.label}</span></p>
          <div className="mt-4 space-y-3">
            {model.kelas.map((kelas) => {
              const probabilitas = prediksi.data.probabilitas[kelas] ?? 0
              const persen = Math.min(100, Math.max(0, probabilitas * 100))
              return (
                <div key={kelas}>
                  <div className="mb-1 flex justify-between text-sm">
                    <span className="capitalize">{kelas}</span><span>{persen.toFixed(0)}%</span>
                  </div>
                  <div role="progressbar" aria-label={`Probabilitas kelas ${kelas}`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={persen}
                    className="h-2 overflow-hidden rounded-full bg-slate-100">
                    <div className={`h-full rounded-full ${WARNA_BATANG[kelas] ?? 'bg-brand-600'}`} style={{ width: `${persen}%` }} />
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </section>
  )
}
