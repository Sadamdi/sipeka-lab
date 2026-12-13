import { type FormEvent, useState } from 'react'

import { input, Pesan, Tombol } from '../components/ui'
import { kirimJson } from '../lib/api'

export default function Login() {
  const [galat, setGalat] = useState<Error | null>(null)
  const [sibuk, setSibuk] = useState(false)

  async function masuk(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setSibuk(true)
    setGalat(null)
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
    <div className="min-h-screen md:grid md:grid-cols-[minmax(0,5fr)_minmax(0,4fr)]">
      <section className="bg-brand-700 px-6 py-8 text-slate-100 md:flex md:flex-col md:justify-between md:px-12 md:py-14">
        <div className="text-lg font-semibold text-white">SiPeKa Lab</div>
        <div className="my-10 max-w-md md:my-0">
          <h1 className="text-3xl leading-tight font-semibold text-white md:text-4xl">
            Komputer mana yang diperbaiki lebih dulu?
          </h1>
          <p className="mt-4 text-slate-200">
            SiPeKa Lab menilai tiap unit komputer laboratorium dengan lima kriteria berbobot, lalu mengurutkannya dengan
            metode Weighted Product. Hasilnya dipakai untuk menentukan unit yang didahulukan saat anggaran terbatas.
          </p>
        </div>
        <p className="hidden text-sm text-slate-300 md:block">
          Program Studi Teknik Informatika, UIN Maulana Malik Ibrahim Malang.
        </p>
      </section>

      <main className="flex items-center px-6 py-10 md:px-14">
        <form onSubmit={masuk} className="w-full max-w-sm">
          <h2 className="text-xl font-semibold">Masuk</h2>
          <p className="mt-1 mb-5 text-sm text-slate-600">Gunakan akun yang dibuat admin laboratorium.</p>
          <label className="block text-sm font-medium" htmlFor="username">Username</label>
          <input id="username" name="username" required autoComplete="username" className={`${input} mt-1 mb-4 w-full`} />
          <label className="block text-sm font-medium" htmlFor="password">Kata sandi</label>
          <input id="password" name="password" type="password" required autoComplete="current-password" className={`${input} mt-1 mb-4 w-full`} />
          <Pesan galat={galat} />
          <Tombol type="submit" disabled={sibuk} className="mt-2 w-full">{sibuk ? 'Memeriksa akun...' : 'Masuk ke sistem'}</Tombol>
        </form>
      </main>
    </div>
  )
}
