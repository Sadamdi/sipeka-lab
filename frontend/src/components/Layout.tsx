import { useEffect, useRef, useState } from 'react'
import { Navigate, NavLink, Outlet } from 'react-router-dom'

import { type Peran, useSaya } from '../lib/data'
import { Memuat } from './ui'

type Menu = { to: string; label: string; peran?: Peran[] }
const KELOMPOK: { judul: string; menu: Menu[] }[] = [
  {
    judul: 'Kerja harian',
    menu: [
      { to: '/', label: 'Beranda' },
      { to: '/unit', label: 'Unit Komputer' },
      { to: '/penilaian', label: 'Input Penilaian' },
      { to: '/peringkat', label: 'Peringkat WP' },
    ],
  },
  {
    judul: 'Prediksi',
    menu: [
      { to: '/model', label: 'Model dan Evaluasi' },
      { to: '/prediksi', label: 'Mode Pengguna' },
      { to: '/riwayat-prediksi', label: 'Riwayat Prediksi', peran: ['admin', 'pimpinan'] },
    ],
  },
  {
    judul: 'Pengaturan',
    menu: [
      { to: '/kriteria', label: 'Kriteria dan Skala' },
      { to: '/pengguna', label: 'Pengguna', peran: ['admin'] },
    ],
  },
  { judul: 'Bantuan', menu: [{ to: '/panduan', label: 'Panduan' }] },
]

const NAMA_PERAN: Record<Peran, string> = { admin: 'Admin', penilai: 'Penilai', pimpinan: 'Pimpinan' }

export default function Layout() {
  const { data: saya, isError, error } = useSaya()
  const [buka, setBuka] = useState(false)
  const tombol = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!buka) return
    const tutup = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setBuka(false)
        tombol.current?.focus()
      }
    }
    addEventListener('keydown', tutup)
    return () => removeEventListener('keydown', tutup)
  }, [buka])

  if (!localStorage.getItem('token')) return <Navigate to="/login" replace />
  if (isError)
    return (
      <p role="alert" className="m-8 max-w-lg rounded-md border border-red-300 bg-red-50 p-4 text-sm text-red-800">
        Server tidak bisa dihubungi: {error.message}. Muat ulang halaman; bila tetap gagal, hubungi admin sistem.
      </p>
    )
  if (!saya) return <div className="p-8"><Memuat teks="Memeriksa sesi masuk..." /></div>

  return (
    <div className="min-h-screen md:flex">
      <a href="#isi" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-white focus:px-3 focus:py-2">
        Lewati ke isi halaman
      </a>
      <aside className="bg-brand-700 text-slate-100 md:sticky md:top-0 md:flex md:h-screen md:w-64 md:shrink-0 md:flex-col">
        <div className="flex items-center justify-between px-4 py-3 md:block md:px-5 md:pt-6 md:pb-4">
          <div>
            <div className="text-lg font-semibold tracking-tight text-white">SiPeKa Lab</div>
            <div className="hidden text-xs text-slate-300 md:block">Prioritas perbaikan komputer laboratorium</div>
          </div>
          <button
            ref={tombol}
            type="button"
            aria-expanded={buka}
            aria-controls="menu-utama"
            onClick={() => setBuka((b) => !b)}
            className="min-h-11 min-w-11 rounded-md border border-slate-300/50 px-3 text-sm font-medium text-white hover:bg-brand-600 md:hidden"
          >
            {buka ? 'Tutup' : 'Menu'}
          </button>
        </div>

        <div id="menu-utama" className={`${buka ? 'block' : 'hidden'} md:flex md:min-h-0 md:flex-1 md:flex-col`}>
          <nav aria-label="Menu utama" className="flex-1 overflow-y-auto px-3 pb-3">
            {KELOMPOK.map((k) => {
              const menu = k.menu.filter((m) => !m.peran || m.peran.includes(saya.peran))
              if (!menu.length) return null
              return (
                <div key={k.judul} className="mt-3">
                  <div className="px-2 pb-1 text-xs font-medium text-slate-300">{k.judul}</div>
                  <ul>
                    {menu.map((m) => (
                      <li key={m.to}>
                        <NavLink
                          to={m.to}
                          end={m.to === '/'}
                          onClick={() => setBuka(false)}
                          className={({ isActive }) =>
                            `flex min-h-11 items-center gap-2 rounded-md px-2 py-2 text-sm transition-colors md:min-h-9 ${
                              isActive ? 'bg-brand-600 font-semibold text-white' : 'text-slate-200 hover:bg-brand-600/60'
                            }`
                          }
                        >
                          {({ isActive }) => (
                            <>
                              <span aria-hidden className={`h-2 w-2 shrink-0 ${isActive ? 'bg-sinyal-600' : 'bg-transparent'}`} />
                              {m.label}
                            </>
                          )}
                        </NavLink>
                      </li>
                    ))}
                  </ul>
                </div>
              )
            })}
          </nav>
          <div className="border-t border-brand-600 px-5 py-4 text-sm">
            <div className="font-medium text-white">{saya.nama}</div>
            <div className="mb-3 text-slate-300">{NAMA_PERAN[saya.peran]}</div>
            <button
              type="button"
              onClick={() => {
                localStorage.removeItem('token')
                location.assign('/login')
              }}
              className="min-h-9 w-full rounded-md border border-slate-300/60 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-600"
            >
              Keluar
            </button>
          </div>
        </div>
      </aside>
      <main id="isi" className="min-w-0 flex-1 px-4 py-6 md:px-10 md:py-8">
        <div className="mx-auto max-w-6xl">
          <Outlet context={saya} />
        </div>
      </main>
    </div>
  )
}
