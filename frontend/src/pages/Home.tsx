import { Judul } from '../components/ui'
import { type Model, type Unit, useAmbil } from '../lib/data'

export default function Home() {
  const unit = useAmbil<{ data: Unit[] }>('/unit')
  const kriteria = useAmbil<unknown[]>('/kriteria')
  const model = useAmbil<Model[]>('/model')
  const kartu = [
    ['Unit komputer', unit.data?.data.filter((u) => u.aktif).length],
    ['Kriteria', kriteria.data?.length],
    ['Model terlatih', model.data?.length],
  ] as const
  return (
    <section>
      <Judul teks="Prioritas Perbaikan Komputer Laboratorium" />
      <p className="text-slate-600">Sistem pendukung keputusan Weighted Product dengan prediksi kelas prioritas.</p>
      <div className="mt-6 grid gap-3 sm:grid-cols-3">
        {kartu.map(([label, n]) => (
          <div key={label} className="rounded-lg border border-slate-200 bg-white p-4">
            <div className="text-sm text-slate-600">{label}</div>
            <div className="text-3xl font-bold">{n ?? '-'}</div>
          </div>
        ))}
      </div>
    </section>
  )
}
