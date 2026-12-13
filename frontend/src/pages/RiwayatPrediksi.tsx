import { Navigate, useOutletContext } from 'react-router-dom'

import { Tabel, Judul, Pesan } from '../components/ui'
import { type Model, type Saya, useAmbil } from '../lib/data'

type LogPrediksi = {
  id: number
  model_id: number
  nilai: Record<string, number>
  label: string
  waktu: string
}

export default function RiwayatPrediksi() {
  const saya = useOutletContext<Saya>()
  const bolehLihat = saya.peran === 'admin' || saya.peran === 'pimpinan'
  const { data: log = [], error } = useAmbil<LogPrediksi[]>('/prediksi/log', bolehLihat)
  const { data: models = [] } = useAmbil<Model[]>('/model', bolehLihat)

  if (!bolehLihat) return <Navigate to="/" replace />

  return (
    <section>
      <Judul teks="Riwayat prediksi" />
      <p className="mb-4 text-sm text-slate-600">Menampilkan riwayat prediksi terbaru yang tersimpan di sistem.</p>
      <Pesan galat={error} />
      {log.length ? (
        <Tabel kepala={['Waktu', 'Model', 'Nilai kriteria', 'Prioritas']}>
          {log.map((item) => (
            <tr key={item.id}>
              <td className="whitespace-nowrap">{new Intl.DateTimeFormat('id-ID', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(item.waktu))}</td>
              <td>{models.find((model) => model.id === item.model_id)?.model ?? `Model #${item.model_id}`}</td>
              <td>{Object.entries(item.nilai).map(([kode, nilai]) => `${kode}: ${nilai}`).join(' · ')}</td>
              <td className="capitalize">{item.label}</td>
            </tr>
          ))}
        </Tabel>
      ) : (
        <p className="rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-600">
          {error ? 'Riwayat belum dapat dimuat.' : 'Belum ada riwayat prediksi.'}
        </p>
      )}
    </section>
  )
}
