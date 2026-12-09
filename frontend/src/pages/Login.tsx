import { type FormEvent, useState } from 'react'

import { input, Pesan, Tombol } from '../components/ui'
import { kirimJson } from '../lib/api'

export default function Login() {
  const [galat, setGalat] = useState<Error | null>(null)
  const [sibuk, setSibuk] = useState(false)

  async function masuk(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setSibuk(true)
    try {
      const isi = Object.fromEntries(new FormData(e.currentTarget))
      const { access_token } = await kirimJson<{ access_token: string }>('POST', '/auth/login', isi)
      localStorage.setItem('token', access_token)
      location.assign('/')
    } catch (err) {
      setGalat(err as Error)
      setSibuk(false)
    }
  }

  return (
    <main className="mx-auto mt-24 max-w-sm rounded-xl border border-slate-200 bg-white p-6">
      <h1 className="text-xl font-bold text-brand-700">SiPeKa Lab</h1>
      <p className="mb-4 text-sm text-slate-600">Prioritas perbaikan komputer laboratorium</p>
      <form onSubmit={masuk} className="flex flex-col gap-3">
        <label className="text-sm">Username<input name="username" required autoComplete="username" className={`${input} mt-1 w-full`} /></label>
        <label className="text-sm">Kata sandi<input name="password" type="password" required autoComplete="current-password" className={`${input} mt-1 w-full`} /></label>
        <Pesan galat={galat} />
        <Tombol type="submit" disabled={sibuk}>{sibuk ? 'Memeriksa...' : 'Masuk'}</Tombol>
      </form>
    </main>
  )
}
