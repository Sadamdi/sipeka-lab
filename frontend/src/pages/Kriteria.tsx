import { type FormEvent, useState } from 'react'
import { useOutletContext } from 'react-router-dom'

import { input, Judul, Pesan, Tabel, Tombol } from '../components/ui'
import { kirimJson } from '../lib/api'
import { type Kriteria, type Saya, useAksi, useAmbil } from '../lib/data'

export default function HalamanKriteria() {
  const admin = useOutletContext<Saya>().peran === 'admin'
  const { data = [], error } = useAmbil<Kriteria[]>('/kriteria')
  const [bobot, setBobot] = useState<Record<string, string>>({})
  const [skalaUntuk, setSkalaUntuk] = useState<number>()
  const aktif = data.filter((k) => k.aktif)
  const nilai = (k: Kriteria) => Number(bobot[k.kode] ?? k.bobot)
  const total = aktif.reduce((a, k) => a + nilai(k), 0)
  const pas = Math.abs(total - 100) < 1e-6

  const simpan = useAksi(async () => {
    await kirimJson('PUT', '/kriteria/bobot', aktif.map((k) => ({ kode: k.kode, bobot: nilai(k) })))
    setBobot({})
  })
  const tambah = useAksi((isi: object) => kirimJson('POST', '/kriteria', isi))
  const ubah = useAksi((k: Kriteria) => kirimJson('PATCH', `/kriteria/${k.id}`, { aktif: !k.aktif }))
  const terpilih = data.find((k) => k.id === skalaUntuk)

  function kirimTambah(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = e.currentTarget
    tambah.mutate(Object.fromEntries(new FormData(f)), { onSuccess: () => f.reset() })
  }

  return (
    <section>
      <Judul teks="Kriteria, bobot, dan skala">
        {admin && <Tombol onClick={() => simpan.mutate()} disabled={!pas || simpan.isPending}>Simpan bobot</Tombol>}
      </Judul>
      <Pesan galat={error ?? simpan.error ?? tambah.error ?? ubah.error} sukses={simpan.isSuccess ? 'Bobot tersimpan. Hitung ulang peringkat agar hasil mengikuti.' : ''} />
      <p className={`mb-2 text-sm ${pas ? 'text-slate-600' : 'text-red-700'}`}>Total bobot kriteria aktif: {total} (harus 100)</p>
      <Tabel kepala={['Kode', 'Nama', 'Jenis', 'Bobot', 'Status', '']}>
        {data.map((k) => (
          <tr key={k.id} className={k.aktif ? '' : 'text-slate-400'}>
            <td className="font-medium">{k.kode}</td>
            <td>{k.nama}</td>
            <td>{k.jenis}</td>
            <td><input aria-label={`Bobot ${k.kode}`} type="number" min={0} max={100} disabled={!admin || !k.aktif} className={`${input} w-24`} value={bobot[k.kode] ?? k.bobot} onChange={(e) => setBobot({ ...bobot, [k.kode]: e.target.value })} /></td>
            <td>{k.aktif ? 'aktif' : 'nonaktif'}</td>
            <td className="space-x-2 whitespace-nowrap">
              <Tombol jenis="sekunder" onClick={() => setSkalaUntuk(k.id)}>Skala</Tombol>
              {admin && <Tombol jenis="sekunder" onClick={() => ubah.mutate(k)}>{k.aktif ? 'Nonaktifkan' : 'Aktifkan'}</Tombol>}
            </td>
          </tr>
        ))}
      </Tabel>
      {terpilih && <Skala key={terpilih.id} kriteria={terpilih} admin={admin} />}
      {admin && (
        <form onSubmit={kirimTambah} className="mt-6 flex flex-wrap gap-2">
          <input name="kode" required placeholder="Kode, mis. C6" aria-label="Kode" className={input} />
          <input name="nama" required placeholder="Nama kriteria" aria-label="Nama" className={input} />
          <select name="jenis" aria-label="Jenis" className={input}><option value="benefit">benefit</option><option value="cost">cost</option></select>
          <Tombol type="submit">Tambah kriteria</Tombol>
        </form>
      )}
    </section>
  )
}

function Skala({ kriteria, admin }: { kriteria: Kriteria; admin: boolean }) {
  const { data, error } = useAmbil<{ nilai: number; deskripsi: string }[]>(`/kriteria/${kriteria.id}/skala`)
  const simpan = useAksi((isi: object) => kirimJson('PUT', `/kriteria/${kriteria.id}/skala`, isi))
  if (!data) return <Pesan galat={error} />

  function kirim(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = new FormData(e.currentTarget)
    simpan.mutate([1, 2, 3, 4, 5].map((n) => ({ nilai: n, deskripsi: String(f.get(`s${n}`)) })))
  }

  return (
    <form className="mt-4 rounded-lg border border-slate-200 bg-white p-4" onSubmit={kirim}>
      <h2 className="mb-2 font-semibold">Skala {kriteria.kode}: {kriteria.nama}</h2>
      {[1, 2, 3, 4, 5].map((n) => (
        <label key={n} className="mb-2 flex items-center gap-2 text-sm">
          <span className="w-4">{n}</span>
          <input name={`s${n}`} required disabled={!admin} className={`${input} flex-1`} defaultValue={data.find((s) => s.nilai === n)?.deskripsi ?? ''} />
        </label>
      ))}
      <Pesan galat={simpan.error} sukses={simpan.isSuccess ? 'Skala tersimpan.' : ''} />
      {admin && <Tombol type="submit">Simpan skala</Tombol>}
    </form>
  )
}
