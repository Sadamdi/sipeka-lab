import { type FormEvent, useState } from 'react'
import { useOutletContext } from 'react-router-dom'

import { usePeriode } from '../components/PilihPeriode'
import { input, Judul, Pesan, Tabel, Tombol } from '../components/ui'
import { kirimJson } from '../lib/api'
import { type Saya, type Unit, useAksi, useAmbil } from '../lib/data'

type UnitLengkap = Unit & { merek?: string }

export default function HalamanUnit() {
  const { peran } = useOutletContext<Saya>()
  const [cari, setCari] = useState('')
  const [edit, setEdit] = useState<UnitLengkap | null>(null)
  const { data, error } = useAmbil<{ data: UnitLengkap[] }>('/unit')
  const { periode, pilih } = usePeriode()
  const tambah = useAksi((isi: object) => kirimJson('POST', '/unit', isi))
  const ubah = useAksi((isi: { id: number; data: object }) => kirimJson('PATCH', `/unit/${isi.id}`, isi.data))
  const hapus = useAksi((id: number) => kirimJson('DELETE', `/unit/${id}`))
  const impor = useAksi(() => kirimJson<{ unit_dibuat: number; nilai_diisi: number }>('POST', `/periode/${periode!.id}/impor-pindai`))
  const tampil = (data?.data ?? []).filter((u) => u.aktif && `${u.nama} ${u.kode_aset} ${u.lab}`.toLowerCase().includes(cari.toLowerCase()))

  function kirimTambah(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = e.currentTarget
    const isi = Object.fromEntries(new FormData(f))
    tambah.mutate({ ...isi, tahun_pengadaan: Number(isi.tahun_pengadaan) || null }, { onSuccess: () => f.reset() })
  }

  function kirimUbah(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!edit) return
    const isi = Object.fromEntries(new FormData(e.currentTarget))
    ubah.mutate(
      { id: edit.id, data: { ...isi, tahun_pengadaan: Number(isi.tahun_pengadaan) || null } },
      { onSuccess: () => setEdit(null) },
    )
  }

  return (
    <section>
      <Judul teks={`Unit komputer (${tampil.length})`}>
        <input aria-label="Cari" placeholder="Cari nama, kode, lab" className={input} value={cari} onChange={(e) => setCari(e.target.value)} />
        {peran === 'admin' && <>{pilih}<Tombol disabled={!periode || impor.isPending} onClick={() => impor.mutate()}>Impor dari pindai</Tombol></>}
      </Judul>
      <Pesan galat={error ?? tambah.error ?? ubah.error ?? hapus.error ?? impor.error} sukses={ubah.isSuccess ? 'Perubahan unit tersimpan.' : impor.data ? `${impor.data.unit_dibuat} unit dibuat, ${impor.data.nilai_diisi} nilai usulan diisi.` : ''} />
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
      {edit && (
        <form key={edit.id} onSubmit={kirimUbah} className="mb-4 rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 font-semibold">Ubah unit {edit.nama}</h2>
          <div className="flex flex-wrap gap-2">
            <input name="kode_aset" required placeholder="Kode aset" aria-label="Ubah kode aset" className={input} defaultValue={edit.kode_aset} />
            <input name="nama" required placeholder="Nama" aria-label="Ubah nama" className={input} defaultValue={edit.nama} />
            <input name="lab" placeholder="Lab" aria-label="Ubah lab" className={input} defaultValue={edit.lab} />
            <input name="merek" placeholder="Merek" aria-label="Ubah merek" className={input} defaultValue={edit.merek ?? ''} />
            <input name="model" placeholder="Model" aria-label="Ubah model" className={input} defaultValue={edit.model} />
            <input name="spesifikasi" placeholder="Spesifikasi" aria-label="Ubah spesifikasi" className={input} defaultValue={edit.spesifikasi} />
            <input name="tahun_pengadaan" type="number" placeholder="Tahun" aria-label="Ubah tahun pengadaan" className={`${input} w-28`} defaultValue={edit.tahun_pengadaan ?? ''} />
            <Tombol type="submit" disabled={ubah.isPending}>Simpan perubahan</Tombol>
            <Tombol jenis="sekunder" onClick={() => setEdit(null)}>Batal</Tombol>
          </div>
        </form>
      )}
      <Tabel kepala={['Kode', 'Nama', 'Lab', 'Model', 'Spesifikasi', 'Tahun', '']}>
        {tampil.map((u) => (
          <tr key={u.id}>
            <td>{u.kode_aset}</td><td className="font-medium">{u.nama}</td><td>{u.lab}</td><td>{u.model}</td>
            <td className="max-w-md truncate" title={u.spesifikasi}>{u.spesifikasi}</td><td>{u.tahun_pengadaan}</td>
            <td>{peran === 'admin' && <div className="flex flex-wrap gap-2">
              <Tombol jenis="sekunder" onClick={() => setEdit(u)}>Ubah</Tombol>
              <Tombol jenis="sekunder" onClick={() => confirm(`Nonaktifkan ${u.nama}?`) && hapus.mutate(u.id)}>Nonaktifkan</Tombol>
            </div>}</td>
          </tr>
        ))}
      </Tabel>
    </section>
  )
}
