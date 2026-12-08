import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { detailPc } from '../lib/monitor'

const ADMIN_KEY = 'monitor_admin_token'

function parse<T>(jsonStr: string, fallback: T): T {
  try {
    return JSON.parse(jsonStr) as T
  } catch {
    return fallback
  }
}

export default function MonitorDetail({ pcId }: { pcId: string }) {
  const adminToken = localStorage.getItem(ADMIN_KEY) ?? ''
  const [tab, setTab] = useState<'live' | 'proses' | 'inventaris'>('live')
  const q = useQuery({
    queryKey: ['monitor-detail', adminToken, pcId],
    queryFn: () => detailPc(adminToken, pcId),
    refetchInterval: 5000,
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

  return (
    <section>
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">{d.host}</h1>
        <a href="#/monitor" className="text-sm text-brand-700 underline">
          kembali
        </a>
      </div>
      <p className="mt-1 text-sm text-slate-500">
        {d.user} · {d.ip} · {d.online ? 'online' : 'offline'} · update tiap 5 detik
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
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <h2 className="font-semibold">CPU</h2>
            <p className="text-sm text-slate-500">{cpu.nama}</p>
            <div className="mt-2 text-3xl font-bold">{cpu.beban ?? 0}%</div>
            <p className="text-xs text-slate-400">
              {cpu.inti} inti / {cpu.utas} utas
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <h2 className="font-semibold">RAM</h2>
            <div className="mt-2 text-3xl font-bold">{ramPakai.toFixed(0)}%</div>
            <p className="text-xs text-slate-400">
              {(ram.total_gb ?? 0) - (ram.bebas_gb ?? 0)} GB terpakai dari {ram.total_gb} GB
            </p>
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
                </tr>
              </thead>
              <tbody>
                {Object.entries(disk).map(([drive, v]) => (
                  <tr key={drive} className="border-t border-slate-100">
                    <td className="py-1 font-medium">{drive}:</td>
                    <td>{v.total_gb} GB</td>
                    <td>{v.bebas_gb} GB</td>
                    <td>
                      {v.total_gb ? (((v.total_gb - (v.bebas_gb ?? 0)) / v.total_gb) * 100).toFixed(0) : '?'}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 sm:col-span-2">
            <h2 className="font-semibold">Jaringan</h2>
            {Object.keys(jaringan).length === 0 && <p className="text-sm text-slate-400">tidak ada adapter aktif</p>}
            <ul className="mt-1 text-sm text-slate-600">
              {Object.entries(jaringan).map(([nama, v]) => (
                <li key={nama}>
                  {nama}: rx {v.rx_mb} MB · tx {v.tx_mb} MB
                </li>
              ))}
            </ul>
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
            </tr>
          </thead>
          <tbody>
            {proses.map((p) => (
              <tr key={p.nama} className="border-t border-slate-100">
                <td className="p-2 font-medium">{p.nama}</td>
                <td className="p-2">{p.jml}</td>
                <td className="p-2">{p.mem_mb} MB</td>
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
