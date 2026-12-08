import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { detailPc, riwayatPc, type TitikRiwayat } from '../lib/monitor'

const ADMIN_KEY = 'monitor_admin_token'

function parse<T>(jsonStr: string, fallback: T): T {
  try {
    return JSON.parse(jsonStr) as T
  } catch {
    return fallback
  }
}

/** Grafik garis SVG ringan tanpa dependensi — deret waktu CPU/RAM. */
function GrafikLive({ titik }: { titik: TitikRiwayat[] }) {
  if (titik.length < 2) {
    return <p className="text-xs text-slate-400">mengumpulkan data grafik… (butuh ±2 pulse)</p>
  }
  const W = 560
  const H = 120
  const t0 = titik[0].t
  const t1 = titik[titik.length - 1].t
  const rentang = Math.max(1, t1 - t0)
  const x = (t: number) => ((t - t0) / rentang) * (W - 4) + 2
  const y = (v: number) => H - 4 - (Math.min(100, Math.max(0, v)) / 100) * (H - 8)
  const garis = (ambil: (p: TitikRiwayat) => number) =>
    titik.map((p, i) => `${i === 0 ? 'M' : 'L'}${x(p.t).toFixed(1)},${y(ambil(p)).toFixed(1)}`).join(' ')
  const cpuPath = garis((p) => parseFloat(p.cpu) || 0)
  const ramPath = garis((p) => parseFloat(p.ram) || 0)
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" style={{ height: 120 }}>
      {[25, 50, 75].map((g) => (
        <line key={g} x1={0} x2={W} y1={y(g)} y2={y(g)} stroke="#f1f5f9" strokeWidth={1} />
      ))}
      <path d={cpuPath} fill="none" stroke="#2563eb" strokeWidth={2} strokeLinejoin="round" />
      <path d={ramPath} fill="none" stroke="#f59e0b" strokeWidth={2} strokeLinejoin="round" />
      <text x={6} y={12} fontSize={10} fill="#2563eb">CPU</text>
      <text x={38} y={12} fontSize={10} fill="#f59e0b">RAM</text>
    </svg>
  )
}

function Gauge({ label, nilai, sub }: { label: string; nilai: number; sub: string }) {
  const warna = nilai >= 90 ? '#dc2626' : nilai >= 70 ? '#f59e0b' : '#2563eb'
  const R = 52
  const KELILING = 2 * Math.PI * R
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 text-center">
      <div className="text-sm font-semibold text-slate-700">{label}</div>
      <svg viewBox="0 0 130 130" className="mx-auto mt-1" style={{ width: 110, height: 110 }}>
        <circle cx={65} cy={65} r={R} fill="none" stroke="#f1f5f9" strokeWidth={11} />
        <circle
          cx={65}
          cy={65}
          r={R}
          fill="none"
          stroke={warna}
          strokeWidth={11}
          strokeLinecap="round"
          strokeDasharray={`${(nilai / 100) * KELILING} ${KELILING}`}
          transform="rotate(-90 65 65)"
          style={{ transition: 'stroke-dasharray 0.6s ease' }}
        />
        <text x={65} y={62} textAnchor="middle" fontSize={26} fontWeight={700} fill="#0f172a">
          {nilai.toFixed(0)}%
        </text>
        <text x={65} y={82} textAnchor="middle" fontSize={10} fill="#94a3b8">
          {sub}
        </text>
      </svg>
    </div>
  )
}

export default function MonitorDetail({ pcId }: { pcId: string }) {
  const adminToken = localStorage.getItem(ADMIN_KEY) ?? ''
  const [tab, setTab] = useState<'live' | 'proses' | 'inventaris'>('live')
  const q = useQuery({
    queryKey: ['monitor-detail', adminToken, pcId],
    queryFn: () => detailPc(adminToken, pcId),
    refetchInterval: 1000, // LIVE: polling 1 detik saat dashboard dibuka
  })
  const rw = useQuery({
    queryKey: ['monitor-riwayat', adminToken, pcId],
    queryFn: () => riwayatPc(adminToken, pcId),
    refetchInterval: 3000,
  })

  if (q.isLoading) return <p className="text-sm text-slate-500">memuat…</p>
  if (q.isError || !q.data)
    return <p className="text-sm text-red-600">PC tidak ditemukan atau token salah.</p>

  const d = q.data
  const cpu = parse<{ beban?: number; nama?: string; inti?: number; utas?: number }>(d.cpu, {})
  const ram = parse<{ total_gb?: number; bebas_gb?: number }>(d.ram, {})
  const disk = parse<Record<string, { total_gb?: number; bebas_gb?: number }>>(d.disk, {})
  const gpu = parse<{ nama: string; driver?: string }[]>(d.gpu, [])
  const jaringan = parse<Record<string, { rx_mb?: number; tx_mb?: number }>>(d.jaringan, {})
  const proses = parse<{ nama: string; mem_mb: number; jml: number }[]>(d.proses_top, [])
  const ramPakai = ram.total_gb ? ((ram.total_gb - (ram.bebas_gb ?? 0)) / ram.total_gb) * 100 : 0
  const umurDetik = q.dataUpdatedAt ? Math.floor(q.dataUpdatedAt / 1000) - (d.waktu || 0) : 999
  const segar = umurDetik <= 45

  return (
    <section>
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">{d.host}</h1>
        <a href="/monitor" className="text-sm text-brand-700 underline">
          kembali
        </a>
      </div>
      <p className="mt-1 flex items-center gap-2 text-sm text-slate-500">
        <span className={`inline-block h-2 w-2 rounded-full ${segar ? 'animate-pulse bg-emerald-500' : 'bg-slate-400'}`} />
        {d.user} · {d.ip} ·{' '}
        <b className={segar ? 'text-emerald-600' : 'text-slate-500'}>{segar ? 'LIVE' : 'offline'}</b>
        {segar && <span className="text-xs">· diperbarui 1 detik lalu</span>}
      </p>

      <div className="mt-4 flex gap-2">
        {(['live', 'proses', 'inventaris'] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`rounded-md px-3 py-1.5 text-sm capitalize ${
              tab === t ? 'bg-brand-700 text-white' : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 'live' && (
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <Gauge label="CPU" nilai={cpu.beban ?? 0} sub={`${cpu.inti} inti / ${cpu.utas} utas`} />
          <Gauge label="RAM" nilai={ramPakai} sub={`${((ram.total_gb ?? 0) - (ram.bebas_gb ?? 0)).toFixed(1)} / ${ram.total_gb} GB`} />

          <div className="rounded-xl border border-slate-200 bg-white p-4 sm:col-span-2">
            <h2 className="font-semibold">Grafik live (2 jam terakhir)</h2>
            <GrafikLive titik={rw.data?.titik ?? []} />
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 sm:col-span-2">
            <h2 className="font-semibold">Disk</h2>
            <table className="mt-2 w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-slate-400">
                  <th>Drive</th>
                  <th>Total</th>
                  <th>Bebas</th>
                  <th>Terpakai</th>
                  <th className="w-1/3">Bar</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(disk).map(([drive, v]) => {
                  const pakai = v.total_gb ? ((v.total_gb - (v.bebas_gb ?? 0)) / v.total_gb) * 100 : 0
                  return (
                    <tr key={drive} className="border-t border-slate-100">
                      <td className="py-1.5 font-medium">{drive}:</td>
                      <td>{v.total_gb} GB</td>
                      <td>{v.bebas_gb} GB</td>
                      <td className={pakai >= 90 ? 'font-semibold text-red-600' : ''}>{pakai.toFixed(0)}%</td>
                      <td>
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                          <div
                            className={`h-full ${pakai >= 90 ? 'bg-red-500' : pakai >= 70 ? 'bg-amber-500' : 'bg-brand-600'}`}
                            style={{ width: `${Math.min(100, pakai)}%` }}
                          />
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 sm:col-span-2">
            <h2 className="font-semibold">Jaringan</h2>
            {Object.keys(jaringan).length === 0 && <p className="text-sm text-slate-400">tidak ada adapter aktif</p>}
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              {Object.entries(jaringan).map(([nama, v]) => (
                <div key={nama} className="rounded-lg border border-slate-100 bg-slate-50 p-2 text-sm">
                  <div className="font-medium text-slate-700">{nama}</div>
                  <div className="text-xs text-slate-500">
                    diterima {v.rx_mb} MB · dikirim {v.tx_mb} MB
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 sm:col-span-2">
            <h2 className="font-semibold">Uptime & jam nyala</h2>
            <p className="mt-1 text-sm text-slate-600">
              Menyala selama <b>{d.uptime_jam || '?'}</b> jam · perkiraan penggunaan{' '}
              <b>{d.jam_nyala_minggu || '?'}</b> jam/minggu
            </p>
          </div>
        </div>
      )}

      {tab === 'proses' && (
        <table className="mt-4 w-full rounded-xl border border-slate-200 bg-white text-sm">
          <thead>
            <tr className="text-left text-xs text-slate-400">
              <th className="p-2">Nama</th>
              <th className="p-2">Jumlah</th>
              <th className="p-2">Memori</th>
              <th className="w-1/2 p-2">Bar</th>
            </tr>
          </thead>
          <tbody>
            {proses.map((p) => (
              <tr key={p.nama} className="border-t border-slate-100">
                <td className="p-2 font-medium">{p.nama}</td>
                <td className="p-2">{p.jml}</td>
                <td className="p-2">{p.mem_mb} MB</td>
                <td className="p-2">
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full bg-brand-600"
                      style={{ width: `${Math.min(100, (p.mem_mb / (proses[0]?.mem_mb || 1)) * 100)}%` }}
                    />
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {tab === 'inventaris' && (
        <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4 text-sm">
          <h2 className="font-semibold">GPU</h2>
          <ul className="mt-1 text-slate-600">
            {gpu.map((g) => (
              <li key={g.nama}>
                {g.nama} (driver {g.driver})
              </li>
            ))}
          </ul>
          <h2 className="mt-3 font-semibold">Inventaris (hasil scan terakhir)</h2>
          {d.scan ? (
            <table className="mt-1 w-full text-sm">
              <tbody>
                {Object.entries(d.scan).map(([k, v]) => (
                  <tr key={k} className="border-t border-slate-100">
                    <td className="py-1 pr-3 text-slate-400">{k}</td>
                    <td>{v || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="text-slate-400">belum ada hasil scan untuk host ini</p>
          )}
        </div>
      )}
    </section>
  )
}
