import { Navigate, NavLink, Outlet } from 'react-router-dom'

import { useSaya } from '../lib/data'
import { Tombol } from './ui'

const MENU = [
  { to: '/', label: 'Beranda' },
  { to: '/kriteria', label: 'Kriteria dan Skala' },
  { to: '/unit', label: 'Unit Komputer' },
  { to: '/penilaian', label: 'Input Penilaian' },
  { to: '/peringkat', label: 'Peringkat WP' },
  { to: '/model', label: 'Model dan Evaluasi' },
  { to: '/prediksi', label: 'Mode Pengguna' },
]

export default function Layout() {
  const { data: saya, isError, error } = useSaya()
  if (!localStorage.getItem('token')) return <Navigate to="/login" replace />
  if (isError) return <p className="p-8 text-red-700">Server tidak bisa dihubungi: {error.message}</p>
  if (!saya) return <p className="p-8 text-slate-600">Memuat...</p>

  const menu = [
    ...MENU,
    ...(saya.peran === 'admin' || saya.peran === 'pimpinan'
      ? [{ to: '/riwayat-prediksi', label: 'Riwayat Prediksi' }]
      : []),
    ...(saya.peran === 'admin' ? [{ to: '/pengguna', label: 'Pengguna' }] : []),
  ]
  return (
    <div className="min-h-screen md:flex">
      <aside className="border-b border-slate-200 bg-white p-4 md:w-60 md:shrink-0 md:border-r md:border-b-0">
        <div className="mb-4 text-lg font-bold text-brand-700">SiPeKa Lab</div>
        <nav className="flex flex-wrap gap-1 md:flex-col">
          {menu.map((m) => (
            <NavLink key={m.to} to={m.to} end={m.to === '/'}
              className={({ isActive }) => `rounded-md px-3 py-2 text-sm ${isActive ? 'bg-brand-50 font-medium text-brand-700' : 'text-slate-600 hover:bg-slate-100'}`}>
              {m.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-4 border-t border-slate-200 pt-3 text-sm">
          <div className="font-medium">{saya.nama}</div>
          <div className="mb-2 text-slate-600">{saya.peran}</div>
          <Tombol jenis="sekunder" onClick={() => { localStorage.removeItem('token'); location.assign('/login') }}>Keluar</Tombol>
        </div>
      </aside>
      <main className="min-w-0 flex-1 p-4 md:p-8">
        <Outlet context={saya} />
      </main>
    </div>
  )
}
