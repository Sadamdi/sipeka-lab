import type { FormEvent } from 'react'

import { input, Judul, Pesan, Tabel, Tombol } from '../components/ui'
import { kirimJson } from '../lib/api'
import { type Saya, useAksi, useAmbil } from '../lib/data'

type Akun = Saya & { aktif: boolean }

export default function Pengguna() {
  const { data = [], error } = useAmbil<Akun[]>('/pengguna')
  const tambah = useAksi((isi: object) => kirimJson('POST', '/pengguna', isi))
  const ubah = useAksi((u: Akun) => kirimJson('PATCH', `/pengguna/${u.id}`, { aktif: !u.aktif }))

  function kirimTambah(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = e.currentTarget
    tambah.mutate(Object.fromEntries(new FormData(f)), { onSuccess: () => f.reset() })
  }

  return (
    <section>
      <Judul teks="Pengguna" />
      <Pesan galat={error ?? tambah.error ?? ubah.error} />
      <form onSubmit={kirimTambah} className="mb-4 flex flex-wrap gap-2">
        <input name="username" required minLength={3} placeholder="Username" aria-label="Username" className={input} />
        <input name="nama" required placeholder="Nama" aria-label="Nama" className={input} />
        <input name="password" type="password" required minLength={8} placeholder="Kata sandi (min. 8)" aria-label="Kata sandi" autoComplete="new-password" className={input} />
        <select name="peran" aria-label="Peran" className={input}><option>penilai</option><option>pimpinan</option><option>admin</option></select>
        <Tombol type="submit">Tambah</Tombol>
      </form>
      <Tabel kepala={['Username', 'Nama', 'Peran', 'Status', '']}>
        {data.map((u) => (
          <tr key={u.id}>
            <td>{u.username}</td><td>{u.nama}</td><td>{u.peran}</td><td>{u.aktif ? 'aktif' : 'nonaktif'}</td>
            <td><Tombol jenis="sekunder" onClick={() => ubah.mutate(u)}>{u.aktif ? 'Nonaktifkan' : 'Aktifkan'}</Tombol></td>
          </tr>
        ))}
      </Tabel>
    </section>
  )
}
