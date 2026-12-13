import { useQueries } from '@tanstack/react-query'
import { useRef, useState } from 'react'
import { useOutletContext } from 'react-router-dom'

import { usePeriode } from '../components/PilihPeriode'
import { input, Judul, Pesan, Tabel, Tombol } from '../components/ui'
import { api, kirimJson, unduh, unggahBerkas } from '../lib/api'
import { type Kriteria, type Saya, type Unit, useAksi, useAmbil } from '../lib/data'

type Nilai = { unit_id: number; nilai: Record<string, number> }
type Skala = { nilai: number; deskripsi: string }

export default function Penilaian() {
  const { peran } = useOutletContext<Saya>()
  const { periode, pilih } = usePeriode()
  const [lab, setLab] = useState('')
  const [status, setStatus] = useState('')
  const [namaBaru, setNamaBaru] = useState('')
  const kriteria = (useAmbil<Kriteria[]>('/kriteria').data ?? []).filter((k) => k.aktif)
  const unit = (useAmbil<{ data: Unit[] }>('/unit').data?.data ?? []).filter((u) => u.aktif)
  const nilai = useAmbil<Nilai[]>(`/periode/${periode?.id}/penilaian`, !!periode)
  const isi = useAksi((a: { unit: number; kode: string; v: number }) => kirimJson('PUT', `/periode/${periode!.id}/penilaian/${a.unit}`, { [a.kode]: a.v }))
  const buat = useAksi(async () => { await kirimJson('POST', '/periode', { nama: namaBaru.trim() }); setNamaBaru('') })
  const kunci = useAksi(() => kirimJson('POST', `/periode/${periode!.id}/kunci`))
  const bisa = peran !== 'pimpinan' && !periode?.terkunci
  const berkas = useRef<HTMLInputElement>(null)
  const [hasilImpor, setHasilImpor] = useState('')
  const templat = useAksi(() => unduh(`/periode/${periode!.id}/template-penilaian`, `template_penilaian_periode_${periode!.id}.xlsx`))
  const impor = useAksi(async (f: File) => {
    const r = await unggahBerkas<{ baru: number; diubah: number; tidak_berubah: number; unit: number }>(`/periode/${periode!.id}/impor-excel`, f)
    setHasilImpor(`Impor berhasil untuk ${r.unit} unit: ${r.baru} nilai baru, ${r.diubah} diubah, ${r.tidak_berubah} sama seperti sebelumnya.`)
  })
  const labs = [...new Set(unit.map((u) => u.lab))].sort()
  const peta = new Map(nilai.data?.map((n) => [n.unit_id, n.nilai]))
  const kodeAktif = kriteria.map((k) => k.kode)
  const lengkap = (uid: number) => kodeAktif.every((kode) => typeof peta.get(uid)?.[kode] === 'number')
  const jumlahLengkap = unit.filter((u) => lengkap(u.id)).length
  const unitTampil = unit.filter((u) => (!lab || u.lab === lab) && (status !== 'belum' || !lengkap(u.id)))
  const skala = useQueries({
    queries: kriteria.map((k) => ({
      queryKey: [`/kriteria/${k.id}/skala`],
      queryFn: () => api<Skala[]>(`/kriteria/${k.id}/skala`),
    })),
  })
  const petaSkala = new Map(kriteria.map((k, i) => [k.kode, skala[i]?.data ?? []]))
  const deskripsi = (kode: string, n: number) => petaSkala.get(kode)?.find((s) => s.nilai === n)?.deskripsi ?? ''
  const galatSkala = skala.find((s) => s.error)?.error

  return (
    <section>
      <Judul teks="Input penilaian">
        {pilih}
        <select aria-label="Lab" className={input} value={lab} onChange={(e) => setLab(e.target.value)}>
          <option value="">Semua lab</option>
          {labs.map((l) => <option key={l}>{l}</option>)}
        </select>
        <select aria-label="Status penilaian" className={input} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Semua unit</option>
          <option value="belum">Belum lengkap</option>
        </select>
        {peran !== 'pimpinan' && periode && <Tombol jenis="sekunder" disabled={templat.isPending} onClick={() => templat.mutate()}>Unduh template Excel</Tombol>}
        {bisa && periode && <Tombol jenis="sekunder" disabled={impor.isPending} onClick={() => berkas.current?.click()}>{impor.isPending ? 'Mengimpor...' : 'Impor dari Excel'}</Tombol>}
        <input ref={berkas} type="file" accept=".xlsx" hidden aria-label="Berkas Excel penilaian" onChange={(e) => { const f = e.target.files?.[0]; setHasilImpor(''); if (f) impor.mutate(f); e.target.value = '' }} />
        {peran === 'admin' && periode && !periode.terkunci && <Tombol jenis="sekunder" onClick={() => confirm('Kunci periode? Nilai tidak bisa diubah lagi.') && kunci.mutate()}>Kunci periode</Tombol>}
      </Judul>
      {peran === 'admin' && (
        <div className="mb-4 flex flex-wrap gap-2">
          <input aria-label="Nama periode baru" placeholder="Periode baru, mis. Ganjil 2026/2027" className={`${input} w-72`} value={namaBaru} onChange={(e) => setNamaBaru(e.target.value)} />
          <Tombol disabled={!namaBaru.trim()} onClick={() => buat.mutate()}>Buat periode</Tombol>
        </div>
      )}
      <Pesan galat={nilai.error ?? isi.error ?? buat.error ?? kunci.error ?? galatSkala ?? impor.error ?? templat.error} sukses={hasilImpor} />
      {periode && <p className="mb-2 text-sm text-slate-600">Sudah dinilai lengkap: {jumlahLengkap} dari {unit.length} unit. {status === 'belum' && `Menampilkan ${unitTampil.length} unit belum lengkap.`}</p>}
      <details className="mb-4 rounded-lg border border-slate-200 bg-white p-3 text-sm">
        <summary className="cursor-pointer font-medium text-brand-700">Panduan skala penilaian</summary>
        <div className="mt-3 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {kriteria.map((k) => (
            <div key={k.id}>
              <h2 className="mb-1 font-semibold">{k.kode}: {k.nama}</h2>
              <ul className="space-y-1">
                {(petaSkala.get(k.kode) ?? []).map((s) => (
                  <li key={s.nilai} className="flex gap-2">
                    <span className="w-4 shrink-0 font-medium">{s.nilai}</span>
                    <span>{s.deskripsi}</span>
                  </li>
                ))}
                {!petaSkala.get(k.kode)?.length && <li className="text-slate-500">Skala belum tersedia.</li>}
              </ul>
            </div>
          ))}
        </div>
      </details>
      <Tabel tetap kepala={['Unit', 'Lab', ...kriteria.map((k) => k.kode)]}>
        {periode && unitTampil.map((u) => (
          <tr key={u.id}>
            <td className="font-medium">{u.nama}</td><td>{u.lab}</td>
            {kriteria.map((k) => {
              const n = peta.get(u.id)?.[k.kode]
              return (
                <td key={k.kode}>
                  <select aria-label={`${k.kode} ${u.nama}`} title={n ? `${k.nama}: ${deskripsi(k.kode, n)}` : k.nama} disabled={!bisa} className={`${input} w-16`} value={n ?? ''} onChange={(e) => isi.mutate({ unit: u.id, kode: k.kode, v: Number(e.target.value) })}>
                    <option value="" disabled>-</option>
                    {[1, 2, 3, 4, 5].map((angka) => <option key={angka} title={deskripsi(k.kode, angka)}>{angka}</option>)}
                  </select>
                </td>
              )
            })}
          </tr>
        ))}
      </Tabel>
    </section>
  )
}
