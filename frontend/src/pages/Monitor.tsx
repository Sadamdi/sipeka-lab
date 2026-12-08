import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { daftarPc, hapusPc, loginDashboard, statistik, type PcRingkas } from '../lib/monitor'

const ADMIN_KEY = 'monitor_admin_token'

function parse<T>(jsonStr: string, fallback: T): T {
  try {
    return JSON.parse(jsonStr) as T
  } catch {
    return fallback
  }
}

function Chip({ online }: { online: boolean }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium ${
        online ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'
      }`}
    >
      <span className={`h-2 w-2 rounded-full ${online ? 'bg-emerald-500' : 'bg-slate-400'}`} />
      {online ? 'Online' : 'Offline'}
    </span>
  )
}

function Bar({ nilai, label }: { nilai: number; label: string }) {
  const warna = nilai >= 90 ? 'bg-red-500' : nilai >= 70 ? 'bg-amber-500' : 'bg-brand-600'
  return (
    <div>
      <div className="flex justify-between text-xs text-slate-500">
        <span>{label}</span>
        <span>{nilai.toFixed(0)}%</span>
      </div>
      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
        <div className={`h-full ${warna}`} style={{ width: `${Math.min(100, nilai)}%` }} />
      </div>
    </div>
  )
}

function KartuPc({ pc, onBuka, onHapus }: { pc: PcRingkas; onBuka: () => void; onHapus: () => void }) {
  const cpu = parse<{ beban?: number; nama?: string; inti?: number }>(pc.cpu, {})
  const ram = parse<{ total_gb?: number; bebas_gb?: number }>(pc.ram, {})
  const diskC = parse<Record<string, { total_gb?: number; bebas_gb?: number }>>(pc.disk, {})['C']
  const ramPakai = ram.total_gb ? ((ram.total_gb - (ram.bebas_gb ?? 0)) / ram.total_gb) * 100 : 0
  const diskPakai = diskC?.total_gb ? ((diskC.total_gb - (diskC.bebas_gb ?? 0)) / diskC.total_gb) * 100 : 0
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0 flex-1">
          <div className="truncate font-semibold text-slate-800">{pc.host || pc.pc_id.slice(0, 10)}</div>
          <div className="mt-0.5 truncate text-xs text-slate-500">
            {pc.user || '—'} · {pc.ip || 'IP ?'} · uptime {pc.uptime_jam || '?'} jam
          </div>
        </div>
        <Chip online={pc.online} />
      </div>
      <div className="mt-3 grid grid-cols-2 gap-3">
        <Bar nilai={cpu.beban ?? 0} label="CPU" />
        <Bar nilai={ramPakai} label="RAM" />
        <Bar nilai={diskPakai} label="Disk C" />
        <div className="text-xs text-slate-500">
          <div>Jam nyala/minggu</div>
          <div className="font-medium text-slate-700">{pc.jam_nyala_minggu || '—'} jam</div>
        </div>
      </div>
      <div className="mt-3 flex items-center justify-between">
        <span className="block max-w-[220px] truncate text-xs text-slate-400" title={cpu.nama}>
          {cpu.nama ?? 'CPU?'}
        </span>
        <div className="flex gap-2">
          <button onClick={onBuka} className="rounded-md border border-slate-200 px-2.5 py-1 text-xs hover:bg-slate-50">
            Detail
          </button>
          <button onClick={onHapus} className="rounded-md border border-red-100 px-2.5 py-1 text-xs text-red-600 hover:bg-red-50">
            Hapus
          </button>
        </div>
      </div>
    </div>
  )
}

export default function Monitor() {
  const [adminToken, setAdminToken] = useState(() => localStorage.getItem(ADMIN_KEY) ?? '')
  const [isiToken, setIsiToken] = useState('')
  const [cari, setCari] = useState('')
  const [saring, setSaring] = useState<'semua' | 'online' | 'offline'>('semua')
  const [loginGagal, setLoginGagal] = useState(false)

  const siap = adminToken.length > 0
  const st = useQuery({ queryKey: ['monitor-stat', adminToken], queryFn: () => statistik(adminToken), enabled: siap, refetchInterval: 10000 })
  const pcs = useQuery({ queryKey: ['monitor-pcs', adminToken], queryFn: () => daftarPc(adminToken), enabled: siap, refetchInterval: 5000 })

  if (!siap) {
    return (
      <section className="max-w-md">
        <h1 className="text-2xl font-bold">Monitor Lab — Login Admin</h1>
        <p className="mt-2 text-sm text-slate-600">Masukkan username dan password dashboard admin.</p>
        <form
          className="mt-4 flex flex-col gap-2"
          onSubmit={async (e) => {
            e.preventDefault()
            try {
              const token = await loginDashboard('admin', isiToken.trim())
              localStorage.setItem(ADMIN_KEY, token)
              setAdminToken(token)
            } catch {
              setLoginGagal(true)
            }
          }}
        >
          <input
            value={isiToken}
            onChange={(e) => {
              setIsiToken(e.target.value)
              setLoginGagal(false)
            }}
            placeholder="Password admin"
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            type="password"
          />
          {loginGagal && <p className="text-xs text-red-600">Password salah.</p>}
          <button className="rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white">Masuk</button>
        </form>
      </section>
    )
  }

  const semua = pcs.data?.pcs ?? []
  const terfilter = semua.filter((p) => {
    if (saring === 'online' && !p.online) return false
    if (saring === 'offline' && p.online) return false
    if (cari && !(p.host + p.user + p.ip).toLowerCase().includes(cari.toLowerCase())) return false
    return true
  })

  return (
    <section>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <h1 className="whitespace-nowrap text-2xl font-bold">Monitor Lab</h1>
        <span className="rounded-lg border border-slate-200 bg-white px-3 py-1.5">
          Total <b>{st.data?.total ?? '…'}</b>
        </span>
        <span className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-emerald-700">
          Online <b>{st.data?.online ?? '…'}</b>
        </span>
        <span className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-slate-500">
          Offline <b>{st.data?.offline ?? '…'}</b>
        </span>
        <button
          className="ml-auto rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-500 hover:bg-slate-50"
          onClick={() => {
            localStorage.removeItem(ADMIN_KEY)
            setAdminToken('')
          }}
        >
          keluar
        </button>
      </div>

      <div className="mt-4 flex items-center gap-2">
        <input
          value={cari}
          onChange={(e) => setCari(e.target.value)}
          placeholder="Cari host / user / IP..."
          className="w-64 rounded-md border border-slate-300 px-3 py-1.5 text-sm"
        />
        <div className="flex gap-2">
          {(['semua', 'online', 'offline'] as const).map((s) => (
            <button
              key={s}
              onClick={() => setSaring(s)}
              className={`rounded-md px-3 py-1.5 text-sm capitalize ${
                saring === s ? 'bg-brand-700 text-white' : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              {s}
            </button>
          ))}
        </div>
        {pcs.isFetching && <span className="text-xs text-slate-400">memuat…</span>}
      </div>

      {pcs.isError && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          Gagal mengambil data ({String(pcs.error).slice(0, 120)}). Token mungkin salah —{' '}
          <button className="underline" onClick={() => { localStorage.removeItem(ADMIN_KEY); setAdminToken('') }}>ganti token</button>
        </div>
      )}

      <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {terfilter.map((p) => (
          <KartuPc
            key={p.pc_id}
            pc={p}
            onBuka={() => {
              window.location.href = `/monitor/${encodeURIComponent(p.pc_id)}`
            }}
            onHapus={() => {
              if (confirm(`Hapus ${p.host} dari dashboard?`)) {
                hapusPc(adminToken, p.pc_id).then(() => pcs.refetch())
              }
            }}
          />
        ))}
      </div>
      {!pcs.isLoading && terfilter.length === 0 && (
        <p className="mt-8 text-sm text-slate-500">
          Belum ada PC. Jalankan <code className="rounded bg-slate-100 px-1">AGENT_PASANG.bat</code> di PC lab — PC baru akan
          muncul otomatis di sini.
        </p>
      )}
      <p className="mt-6 text-xs text-slate-400">
        Data diperbarui tiap 5 detik. <Link to="/" className="underline">Kembali ke beranda</Link>
      </p>
    </section>
  )
}
