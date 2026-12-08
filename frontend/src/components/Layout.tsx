import { NavLink, Outlet } from 'react-router-dom'

const MENU = [
  { to: '/', label: 'Beranda' },
  { to: '/monitor', label: 'Monitor Lab' },
  { to: '/kriteria', label: 'Kriteria dan Skala' },
  { to: '/unit', label: 'Unit Komputer' },
  { to: '/penilaian', label: 'Input Penilaian' },
  { to: '/peringkat', label: 'Peringkat WP' },
  { to: '/prediksi', label: 'Prediksi' },
]

export default function Layout() {
  return (
    <div className="flex min-h-screen">
      <aside className="w-60 shrink-0 border-r border-slate-200 bg-white p-4">
        <div className="mb-6 text-lg font-bold text-brand-700">SiPeKa Lab</div>
        <nav className="flex flex-col gap-1">
          {MENU.map((m) => (
            <NavLink
              key={m.to}
              to={m.to}
              end={m.to === '/'}
              className={({ isActive }) =>
                `rounded-md px-3 py-2 text-sm ${isActive ? 'bg-brand-50 font-medium text-brand-700' : 'text-slate-600 hover:bg-slate-100'}`
              }
            >
              {m.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="flex-1 p-8">
        <Outlet />
      </main>
    </div>
  )
}
