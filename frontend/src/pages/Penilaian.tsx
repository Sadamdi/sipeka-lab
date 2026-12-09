import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'

import { usePeriode } from '../components/PilihPeriode'
import { input, Judul, Pesan, Tabel, Tombol } from '../components/ui'
import { kirimJson } from '../lib/api'
import { type Kriteria, type Saya, type Unit, useAksi, useAmbil } from '../lib/data'

type Nilai = { unit_id: number; nilai: Record<string, number> }

export default function Penilaian() {
  const { peran } = useOutletContext<Saya>()
  const { periode, pilih } = usePeriode()
  const [lab, setLab] = useState('')
  const [namaBaru, setNamaBaru] = useState('')
  const kriteria = (useAmbil<Kriteria[]>('/kriteria').data ?? []).filter((k) => k.aktif)
  const unit = (useAmbil<{ data: Unit[] }>('/unit').data?.data ?? []).filter((u) => u.aktif)
  const nilai = useAmbil<Nilai[]>(`/periode/${periode?.id}/penilaian`, !!periode)
  const isi = useAksi((a: { unit: number; kode: string; v: number }) => kirimJson('PUT', `/periode/${periode!.id}/penilaian/${a.unit}`, { [a.kode]: a.v }))
  const buat = useAksi(async () => { await kirimJson('POST', '/periode', { nama: namaBaru.trim() }); setNamaBaru('') })
  const kunci = useAksi(() => kirimJson('POST', `/periode/${periode!.id}/kunci`))
  const bisa = peran !== 'pimpinan' && !periode?.terkunci
  const labs = [...new Set(unit.map((u) => u.lab))].sort()
  const peta = new Map(nilai.data?.map((n) => [n.unit_id, n.nilai]))

  return (
    <section>
      <Judul teks="Input penilaian">
        {pilih}
        <select aria-label="Lab" className={input} value={lab} onChange={(e) => setLab(e.target.value)}>
          <option value="">Semua lab</option>
          {labs.map((l) => <option key={l}>{l}</option>)}
        </select>
        {peran === 'admin' && periode && !periode.terkunci && <Tombol jenis="sekunder" onClick={() => confirm('Kunci periode? Nilai tidak bisa diubah lagi.') && kunci.mutate()}>Kunci periode</Tombol>}
      </Judul>
      {peran === 'admin' && (
        <div className="mb-4 flex flex-wrap gap-2">
          <input aria-label="Nama periode baru" placeholder="Periode baru, mis. Ganjil 2026/2027" className={`${input} w-72`} value={namaBaru} onChange={(e) => setNamaBaru(e.target.value)} />
          <Tombol disabled={!namaBaru.trim()} onClick={() => buat.mutate()}>Buat periode</Tombol>
        </div>
      )}
      <Pesan galat={nilai.error ?? isi.error ?? buat.error ?? kunci.error} />
      <Tabel kepala={['Unit', 'Lab', ...kriteria.map((k) => k.kode)]}>
        {periode && unit.filter((u) => !lab || u.lab === lab).map((u) => (
          <tr key={u.id}>
            <td className="font-medium">{u.nama}</td><td>{u.lab}</td>
            {kriteria.map((k) => (
              <td key={k.kode}>
                <select aria-label={`${k.kode} ${u.nama}`} title={k.nama} disabled={!bisa} className={`${input} w-16`} value={peta.get(u.id)?.[k.kode] ?? ''} onChange={(e) => isi.mutate({ unit: u.id, kode: k.kode, v: Number(e.target.value) })}>
                  <option value="" disabled>-</option>
                  {[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}
                </select>
              </td>
            ))}
          </tr>
        ))}
      </Tabel>
    </section>
  )
}
