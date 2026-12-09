import { type FormEvent, useState } from 'react'
import { useOutletContext } from 'react-router-dom'

import { usePeriode } from '../components/PilihPeriode'
import { input, Judul, Pesan, Tabel, Tombol } from '../components/ui'
import { kirimJson } from '../lib/api'
import { type Saya, type Unit, useAksi, useAmbil } from '../lib/data'

export default function HalamanUnit() {
  const { peran } = useOutletContext<Saya>()
  const [cari, setCari] = useState('')
  const { data, error } = useAmbil<{ data: Unit[] }>('/unit')
  const { periode, pilih } = usePeriode()
  const tambah = useAksi((isi: object) => kirimJson('POST', '/unit', isi))
  const hapus = useAksi((id: number) => kirimJson('DELETE', `/unit/${id}`))
  const impor = useAksi(() => kirimJson<{ unit_dibuat: number; nilai_diisi: number }>('POST', `/periode/${periode!.id}/impor-pindai`))
  const tampil = (data?.data ?? []).filter((u) => u.aktif && `${u.nama} ${u.kode_aset} ${u.lab}`.toLowerCase().includes(cari.toLowerCase()))

  function kirimTambah(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = e.currentTarget
    const isi = Object.fromEntries(new FormData(f))
    tambah.mutate({ ...isi, tahun_pengadaan: Number(isi.tahun_pengadaan) || null }, { onSuccess: () => f.reset() })
  }

  return (
    <section>
      <Judul teks={`Unit komputer (${tampil.length})`}>
        <input aria-label="Cari" placeholder="Cari nama, kode, lab" className={input} value={cari} onChange={(e) => setCari(e.target.value)} />
        {peran === 'admin' && <>{pilih}<Tombol disabled={!periode || impor.isPending} onClick={() => impor.mutate()}>Impor dari pindai</Tombol></>}
      </Judul>
      <Pesan galat={error ?? tambah.error ?? hapus.error ?? impor.error} sukses={impor.data ? `${impor.data.unit_dibuat} unit dibuat, ${impor.data.nilai_diisi} nilai usulan diisi.` : ''} />
      {peran !== 'pimpinan' && (
        <form onSubmit={kirimTambah} className="mb-4 flex flex-wrap gap-2">
          <input name="kode_aset" required placeholder="Kode aset" aria-label="Kode aset" className={input} />
          <input name="nama" required placeholder="Nama" aria-label="Nama" className={input} />
          <input name="lab" placeholder="Lab" aria-label="Lab" className={input} />
          <input name="spesifikasi" placeholder="Spesifikasi" aria-label="Spesifikasi" className={input} />
          <input name="tahun_pengadaan" type="number" placeholder="Tahun" aria-label="Tahun pengadaan" className={`${input} w-28`} />
          <Tombol type="submit">Tambah unit</Tombol>
        </form>
      )}
      <Tabel kepala={['Kode', 'Nama', 'Lab', 'Model', 'Spesifikasi', 'Tahun', '']}>
        {tampil.map((u) => (
          <tr key={u.id}>
            <td>{u.kode_aset}</td><td className="font-medium">{u.nama}</td><td>{u.lab}</td><td>{u.model}</td>
            <td className="max-w-md truncate" title={u.spesifikasi}>{u.spesifikasi}</td><td>{u.tahun_pengadaan}</td>
            <td>{peran === 'admin' && <Tombol jenis="sekunder" onClick={() => confirm(`Nonaktifkan ${u.nama}?`) && hapus.mutate(u.id)}>Nonaktifkan</Tombol>}</td>
          </tr>
        ))}
      </Tabel>
    </section>
  )
}
