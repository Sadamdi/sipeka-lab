import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'

import { usePeriode } from '../components/PilihPeriode'
import { Judul, Pesan, Tabel, Tombol, WARNA } from '../components/ui'
import { kirimJson, unduh } from '../lib/api'
import { type Saya, useAksi, useAmbil } from '../lib/data'

type Hasil = { bobot: Record<string, number>; data: { peringkat: number; unit_id: number; nama: string; lab: string; s: number; v: number; kelas: string }[] }
type Rinci = { s: number; v: number; rincian: { kode: string; nilai: number; pangkat: number }[] }

export default function Peringkat() {
  const { peran } = useOutletContext<Saya>()
  const { periode, pilih } = usePeriode()
  const [rinci, setRinci] = useState<{ id: number; nama: string }>()
  const hasil = useAmbil<Hasil>(`/periode/${periode?.id}/hasil`, !!periode)
  const detail = useAmbil<Rinci>(`/periode/${periode?.id}/hasil/${rinci?.id}`, !!periode && !!rinci)
  const hitung = useAksi(() => kirimJson<{ dihitung: number }>('POST', `/periode/${periode!.id}/hitung`))
  const ekspor = useAksi(() => unduh(`/periode/${periode!.id}/laporan`, `peringkat_periode_${periode!.id}.xlsx`))

  return (
    <section>
      <Judul teks="Peringkat Weighted Product">
        {pilih}
        {peran !== 'pimpinan' && <Tombol disabled={!periode || hitung.isPending} onClick={() => hitung.mutate()}>Hitung</Tombol>}
        {peran !== 'penilai' && <Tombol jenis="sekunder" disabled={!hasil.data?.data.length} onClick={() => ekspor.mutate()}>Unduh Excel</Tombol>}
      </Judul>
      <Pesan galat={hasil.error ?? hitung.error ?? ekspor.error} sukses={hitung.data ? `${hitung.data.dihitung} unit dihitung.` : ''} />
      {hasil.data && <p className="mb-2 text-sm text-slate-600">Bobot ternormalisasi: {Object.entries(hasil.data.bobot).map(([k, w]) => `${k} ${w.toFixed(2)}`).join(', ')}</p>}
      {rinci && detail.data && (
        <div className="mb-4 rounded-lg border border-slate-200 bg-white p-4 text-sm">
          <h2 className="font-semibold">Rincian {rinci.nama}</h2>
          <p>S = {detail.data.rincian.map((r) => `${r.nilai}^${r.pangkat.toFixed(2)}`).join(' × ')} = {detail.data.s.toFixed(6)}</p>
          <p>V = {detail.data.v.toFixed(6)}</p>
        </div>
      )}
      <Tabel kepala={['Peringkat', 'Unit', 'Lab', 'S', 'V', 'Kelas', '']}>
        {hasil.data?.data.map((d) => (
          <tr key={d.unit_id}>
            <td className="font-medium">{d.peringkat}</td><td>{d.nama}</td><td>{d.lab}</td><td>{d.s.toFixed(4)}</td><td>{d.v.toFixed(5)}</td>
            <td><span className={`rounded px-2 py-0.5 ${WARNA[d.kelas]}`}>{d.kelas}</span></td>
            <td><Tombol jenis="sekunder" onClick={() => setRinci({ id: d.unit_id, nama: d.nama })}>Rincian</Tombol></td>
          </tr>
        ))}
      </Tabel>
    </section>
  )
}
