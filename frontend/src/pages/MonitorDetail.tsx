import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { detailPc, riwayatPc, type TitikRiwayat } from '../lib/monitor'
import {
  baca, fmtBps, fmtJam, fmtMb, parse, umur, warna,
  type Adapter, type Proses, type Statik,
} from '../lib/telemetri'

const ADMIN_KEY = 'monitor_admin_token'

/* ---------------- grafik garis SVG tanpa dependensi ---------------- */
interface Seri {
  label: string
  warna: string
  ambil: (p: TitikRiwayat) => number
}

function Grafik({ titik, seri, satuan }: { titik: TitikRiwayat[]; seri: Seri[]; satuan?: string }) {
  if (titik.length < 2) {
    return (
      <p style={{ fontSize: 12, color: 'var(--m-muted)', margin: '8px 0' }}>
        mengumpulkan data grafik… (butuh ±2 pulse)
      </p>
    )
  }
  const W = 640
  const H = 150
  const t0 = titik[0].t
  const t1 = titik[titik.length - 1].t
  const rentang = Math.max(1, t1 - t0)
  const semua = seri.flatMap((s) => titik.map((p) => s.ambil(p))).filter((v) => isFinite(v))
  const maks = Math.max(1, ...semua) * 1.1
  const x = (t: number) => ((t - t0) / rentang) * (W - 6) + 3
  const y = (v: number) => H - 6 - (Math.max(0, Math.min(maks, v)) / maks) * (H - 12)
  return (
    <div>
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: 150, display: 'block' }}>
        {[0.25, 0.5, 0.75].map((g) => (
          <line key={g} x1={0} x2={W} y1={y(maks * g)} y2={y(maks * g)} stroke="#232b36" strokeWidth={1} />
        ))}
        {seri.map((s) => (
          <path
            key={s.label}
            d={titik
              .map((p, i) => `${i === 0 ? 'M' : 'L'}${x(p.t).toFixed(1)},${y(s.ambil(p)).toFixed(1)}`)
              .join(' ')}
            fill="none"
            stroke={s.warna}
            strokeWidth={1.7}
            strokeLinejoin="round"
          />
        ))}
      </svg>
      <div style={{ display: 'flex', gap: 14, fontSize: 11, color: 'var(--m-muted)', marginTop: 2 }}>
        {seri.map((s) => (
          <span key={s.label}>
            <span style={{ display: 'inline-block', width: 9, height: 2.5, background: s.warna, marginRight: 5, verticalAlign: 'middle' }} />
            {s.label}
          </span>
        ))}
        {satuan && <span style={{ marginLeft: 'auto' }}>puncak {maks.toFixed(0)} {satuan}</span>}
      </div>
    </div>
  )
}

/* ---------------- gauge donat ---------------- */
function Gauge({ label, nilai, sub }: { label: string; nilai: number; sub?: string }) {
  const R = 46
  const K = 2 * Math.PI * R
  const w = warna(nilai)
  return (
    <div style={{ textAlign: 'center' }}>
      <svg viewBox="0 0 110 110" style={{ width: 98, height: 98 }}>
        <circle cx={55} cy={55} r={R} fill="none" stroke="var(--m-panel2)" strokeWidth={9} />
        <circle
          cx={55}
          cy={55}
          r={R}
          fill="none"
          stroke={w}
          strokeWidth={9}
          strokeLinecap="round"
          strokeDasharray={`${(Math.min(100, Math.max(0, nilai)) / 100) * K} ${K}`}
          transform="rotate(-90 55 55)"
          style={{ transition: 'stroke-dasharray 0.5s ease' }}
        />
        <text x={55} y={54} textAnchor="middle" fontSize={21} fontWeight={700} fill="var(--m-text)" fontFamily="var(--m-mono)">
          {nilai.toFixed(0)}
        </text>
        <text x={55} y={70} textAnchor="middle" fontSize={9} fill="var(--m-muted)">
          %
        </text>
      </svg>
      <div style={{ fontSize: 11.5, color: 'var(--m-muted)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>{label}</div>
      {sub && <div style={{ fontSize: 10.5, color: 'var(--m-muted)', marginTop: 1 }}>{sub}</div>}
    </div>
  )
}

/* ---------------- baris nilai ---------------- */
function Baris({ label, nilai, kanan }: { label: string; nilai: number; kanan?: string }) {
  return (
    <div style={{ marginBottom: 7 }}>
      <div className="barrow">
        <span>{label}</span>
        <b>{kanan ?? `${nilai.toFixed(1)}%`}</b>
      </div>
      <div className="bar">
        <i style={{ width: `${Math.min(100, Math.max(0, nilai))}%`, background: warna(nilai) }} />
      </div>
    </div>
  )
}

/* ---------------- inti CPU ---------------- */
function IntiCpu({ inti }: { inti: { i: number; util?: number; mhz?: number }[] }) {
  if (!inti.length) return <p style={{ fontSize: 12, color: 'var(--m-muted)' }}>data per-inti tidak tersedia</p>
  return (
    <div className="coregrid">
      {inti.map((c) => {
        const u = Math.min(100, Math.max(0, c.util ?? 0))
        return (
          <div className="core" key={c.i}>
            <div className="lbl">#{c.i}</div>
            <div className="barv">
              <i style={{ height: `${u}%`, background: warna(u) }} />
            </div>
            <div className="pct" style={{ color: warna(u) }}>{u.toFixed(0)}%</div>
            {c.mhz ? <div className="lbl" style={{ fontSize: 8.5 }}>{(c.mhz / 1000).toFixed(1)}G</div> : null}
          </div>
        )
      })}
    </div>
  )
}

/* ---------------- halaman ---------------- */
export default function MonitorDetail({ pcId }: { pcId: string }) {
  const adminToken = localStorage.getItem(ADMIN_KEY) ?? ''
  const [tab, setTab] = useState<'live' | 'proses' | 'jaringan' | 'hardware' | 'aplikasi'>('live')

  const q = useQuery({
    queryKey: ['monitor-detail', adminToken, pcId],
    queryFn: () => detailPc(adminToken, pcId),
    refetchInterval: 1000,
  })
  const rw = useQuery({
    queryKey: ['monitor-riwayat', adminToken, pcId],
    queryFn: () => riwayatPc(adminToken, pcId),
    refetchInterval: 3000,
  })

  if (q.isLoading) return <div className="mon"><p style={{ fontSize: 13, color: 'var(--m-muted)' }}>memuat…</p></div>
  if (q.isError || !q.data) return <div className="mon"><p style={{ fontSize: 13, color: 'var(--m-bad)' }}>PC tidak ditemukan atau token salah.</p></div>

  const pc = q.data
  const { cpu, ram, disk, gpu, adapter, wifi, baterai, proses, statik } = baca(pc)
  const titik = rw.data?.titik ?? []
  const pakaiRam = ram.persen ?? (ram.total_gb ? ((ram.total_gb - (ram.tersedia_gb ?? 0)) / ram.total_gb) * 100 : 0)
  const umurDetik = Math.max(0, Math.floor(q.dataUpdatedAt / 1000) - (pc.waktu || 0))
  const segar = umurDetik <= 30
  const vol = disk.volume ?? []
  const fisik = disk.fisik ?? []
  const netRx = adapter.reduce((a, b) => a + (b.rx_bps ?? 0), 0)
  const netTx = adapter.reduce((a, b) => a + (b.tx_bps ?? 0), 0)
  const diskR = fisik.reduce((a, b) => a + (b.baca_bps ?? 0), 0)
  const diskW = fisik.reduce((a, b) => a + (b.tulis_bps ?? 0), 0)

  return (
    <div className="mon">
      {/* kepala */}
      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10, marginBottom: 4 }}>
        <h1 style={{ fontSize: 20, margin: 0, fontWeight: 600 }}>{pc.host}</h1>
        <span className={`chip ${segar ? 'ok' : 'bad'}`}>
          <span className={`dot ${segar ? 'ok' : 'bad'}`} style={{ marginRight: 0 }} />
          {segar ? 'LIVE' : 'offline'}
        </span>
        <span style={{ fontSize: 12, color: 'var(--m-muted)' }}>
          {pc.user} · <span className="angka">{pc.ip}</span> · {umur(umurDetik)}
        </span>
        <div style={{ flex: 1 }} />
        <a href="/monitor" className="btn sm" style={{ textDecoration: 'none' }}>
          ← kembali
        </a>
      </div>

      <div className="tabs" style={{ marginTop: 10 }}>
        {(['live', 'proses', 'jaringan', 'hardware', 'aplikasi'] as const).map((t) => (
          <button key={t} className={tab === t ? 'on' : ''} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {tab === 'live' && (
        <>
          <div style={{ display: 'grid', gap: 12, gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', marginBottom: 12 }}>
            <div className="panel" style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'center' }}>
              <Gauge label="CPU" nilai={cpu.beban ?? 0} sub={`${cpu.inti ?? '?'} inti / ${cpu.utas ?? '?'} utas`} />
              <Gauge label="RAM" nilai={pakaiRam} sub={`${(ram.dipakai_gb ?? 0).toFixed(1)} / ${ram.total_gb ?? '?'} GB`} />
            </div>
            <div className="panel">
              <h2>Ringkas</h2>
              <div className="kv" style={{ fontSize: 12 }}>
                <div>Proses</div>
                <div>{cpu.proses ?? '—'}</div>
                <div>Utas</div>
                <div>{cpu.utas_total ?? '—'}</div>
                <div>Handle</div>
                <div>{cpu.handle ?? '—'}</div>
                <div>Uptime</div>
                <div>{fmtJam(pc.uptime_jam)}</div>
                <div>Jam/minggu</div>
                <div>{pc.jam_nyala_minggu ? `${pc.jam_nyala_minggu} jam` : '—'}</div>
              </div>
            </div>
            <div className="panel">
              <h2>Daya & Suhu</h2>
              <div className="kv" style={{ fontSize: 12 }}>
                <div>Daya CPU</div>
                <div>{cpu.daya_w ? `${cpu.daya_w} W` : '—'}</div>
                <div>Suhu CPU</div>
                <div style={{ color: cpu.suhu_c && cpu.suhu_c > 85 ? 'var(--m-bad)' : undefined }}>
                  {cpu.suhu_c != null ? `${cpu.suhu_c} °C` : '—'}
                </div>
                <div>Baterai</div>
                <div>{baterai ? `${baterai.persen}% (${baterai.status})` : '—'}</div>
                <div>Tegangan</div>
                <div>{baterai?.tegangan_mv ? `${(baterai.tegangan_mv / 1000).toFixed(2)} V` : '—'}</div>
                <div>Laju</div>
                <div>
                  {baterai?.laju_isi_mw ? `${(baterai.laju_isi_mw / 1000).toFixed(1)} W isi` : baterai?.laju_buang_mw ? `${(baterai.laju_buang_mw / 1000).toFixed(1)} W buang` : '—'}
                </div>
              </div>
            </div>
          </div>

          <div className="grid w2" style={{ marginBottom: 12 }}>
            <div className="panel span2">
              <h2>
                CPU per inti <span className="kanan">{cpu.nama?.replace(/\(R\)|\(TM\)/g, '')}</span>
              </h2>
              <IntiCpu inti={cpu.tiap_inti ?? []} />
            </div>
          </div>

          <div className="grid w2" style={{ marginBottom: 12 }}>
            <div className="panel">
              <h2>Grafik CPU / RAM (2 jam)</h2>
              <Grafik
                titik={titik}
                satuan="%"
                seri={[
                  { label: 'CPU %', warna: '#49d6e6', ambil: (p) => parseFloat(p.cpu) || 0 },
                  { label: 'RAM %', warna: '#b58cff', ambil: (p) => parseFloat(p.ram) || 0 },
                ]}
              />
            </div>
            <div className="panel">
              <h2>Grafik Jaringan</h2>
              <Grafik
                titik={titik}
                satuan="KB/s"
                seri={[
                  { label: 'terima', warna: '#5ad17a', ambil: (p) => (parseFloat(p.rx ?? '0') || 0) / 1024 },
                  { label: 'kirim', warna: '#ff9f5a', ambil: (p) => (parseFloat(p.tx ?? '0') || 0) / 1024 },
                ]}
              />
            </div>
            <div className="panel">
              <h2>Grafik Disk</h2>
              <Grafik
                titik={titik}
                satuan="KB/s"
                seri={[
                  { label: 'baca', warna: '#49d6e6', ambil: (p) => (parseFloat(p.disk_r ?? '0') || 0) / 1024 },
                  { label: 'tulis', warna: '#f2c14e', ambil: (p) => (parseFloat(p.disk_w ?? '0') || 0) / 1024 },
                ]}
              />
            </div>
            <div className="panel">
              <h2>Grafik Suhu & Daya</h2>
              {titik.some((p) => p.suhu || p.daya) ? (
                <Grafik
                  titik={titik}
                  seri={[
                    { label: 'suhu °C', warna: '#ff6b8b', ambil: (p) => parseFloat(p.suhu ?? '0') || 0 },
                    { label: 'daya W', warna: '#f2c14e', ambil: (p) => parseFloat(p.daya ?? '0') || 0 },
                  ]}
                />
              ) : (
                <p style={{ fontSize: 12, color: 'var(--m-muted)' }}>sensor suhu/daya tidak terdeteksi di PC ini</p>
              )}
            </div>
          </div>

          <div className="grid w2">
            <div className="panel">
              <h2>
                Penyimpanan <span className="kanan">{fmtBps(diskR)} baca · {fmtBps(diskW)} tulis</span>
              </h2>
              {vol.map((v) => {
                const pakai = v.total_gb ? ((v.total_gb - (v.bebas_gb ?? 0)) / v.total_gb) * 100 : 0
                return (
                  <Baris
                    key={v.nama}
                    label={`${v.nama} ${v.label ?? ''} (${v.fs ?? '?'})`}
                    nilai={pakai}
                    kanan={`${(v.bebas_gb ?? 0).toFixed(1)} / ${v.total_gb ?? '?'} GB bebas`}
                  />
                )
              })}
              <table style={{ marginTop: 8 }}>
                <thead>
                  <tr>
                    <th>Disk</th>
                    <th>Baca</th>
                    <th>Tulis</th>
                    <th>Latensi</th>
                    <th>Sibuk</th>
                  </tr>
                </thead>
                <tbody>
                  {fisik.map((f) => (
                    <tr key={f.nama}>
                      <td className="nama">{f.nama}</td>
                      <td>{fmtBps(f.baca_bps)}</td>
                      <td>{fmtBps(f.tulis_bps)}</td>
                      <td>{f.lat_baca_ms?.toFixed(1) ?? '—'} ms</td>
                      <td>{f.sibuk?.toFixed(0) ?? '—'}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="panel">
              <h2>Memori</h2>
              <Baris label="RAM terpakai" nilai={pakaiRam} kanan={`${(ram.dipakai_gb ?? 0).toFixed(1)} / ${ram.total_gb ?? '?'} GB`} />
              <div className="kv" style={{ fontSize: 12, marginTop: 6 }}>
                <div>Committed</div>
                <div>{ram.committed_gb ?? '—'} / {ram.commit_limit_gb ?? '—'} GB</div>
                <div>Cache</div>
                <div>{ram.cache_gb ?? '—'} GB</div>
                <div>Pool paged</div>
                <div>{ram.pool_paged_mb ?? '—'} MB</div>
                <div>Pool nonpaged</div>
                <div>{ram.pool_nonpaged_mb ?? '—'} MB</div>
                <div>Pages/det</div>
                <div>{ram.pages_detik ?? '—'}</div>
                <div>Page faults/det</div>
                <div>{ram.page_fault_detik ?? '—'}</div>
              </div>
              <h2 style={{ marginTop: 12 }}>Modul RAM</h2>
              <table>
                <thead>
                  <tr>
                    <th>Slot</th>
                    <th>Tipe</th>
                    <th>GB</th>
                    <th>Speed</th>
                  </tr>
                </thead>
                <tbody>
                  {(statik.ram_modul ?? []).map((m) => (
                    <tr key={m.slot}>
                      <td className="nama">{m.slot.replace('Controller', 'C')}</td>
                      <td>{m.tipe} {m.bentuk}</td>
                      <td>{m.gb}</td>
                      <td>{m.speed_terpasang ?? m.speed} MT/s</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {tab === 'proses' && (
        <div className="panel">
          <h2>
            Proses teratas ({proses.length}) <span className="kanan">memori · utas · handle</span>
          </h2>
          <table>
            <thead>
              <tr>
                <th>Nama</th>
                <th>PID</th>
                <th>Jml</th>
                <th>Memori</th>
                <th>Privat</th>
                <th>Utas</th>
                <th>Handle</th>
                <th style={{ width: '22%' }}>Porsi</th>
              </tr>
            </thead>
            <tbody>
              {proses.map((p: Proses) => (
                <tr key={`${p.nama}-${p.pid}`}>
                  <td className="nama">{p.nama}</td>
                  <td>{p.pid}</td>
                  <td>{p.jml}</td>
                  <td>{fmtMb(p.ws_mb ?? p.mem_mb)}</td>
                  <td>{fmtMb(p.priv_mb)}</td>
                  <td>{p.utas}</td>
                  <td>{p.handle}</td>
                  <td>
                    <div className="bar" style={{ margin: 0 }}>
                      <i
                        style={{
                          width: `${Math.min(100, ((p.ws_mb ?? p.mem_mb) / (proses[0]?.ws_mb ?? proses[0]?.mem_mb ?? 1)) * 100)}%`,
                        }}
                      />
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'jaringan' && (
        <div className="grid w2">
          <div className="panel">
            <h2>
              Adapter aktif <span className="kanan">{fmtBps(netRx)} ↓ · {fmtBps(netTx)} ↑</span>
            </h2>
            <table>
              <thead>
                <tr>
                  <th>Adapter</th>
                  <th>Terima</th>
                  <th>Kirim</th>
                  <th>Paket</th>
                  <th>Galat</th>
                </tr>
              </thead>
              <tbody>
                {adapter.map((a: Adapter) => (
                  <tr key={a.nama}>
                    <td className="nama">{a.nama.replace('Intel[R] ', '')}</td>
                    <td>{fmtBps(a.rx_bps)}</td>
                    <td>{fmtBps(a.tx_bps)}</td>
                    <td>{a.pkt_rx?.toFixed(0)} / {a.pkt_tx?.toFixed(0)}</td>
                    <td>{a.err_in}/{a.err_out}</td>
                  </tr>
                ))}
                {adapter.length === 0 && (
                  <tr>
                    <td colSpan={5} style={{ color: 'var(--m-muted)' }}>tidak ada adapter aktif</td>
                  </tr>
                )}
              </tbody>
            </table>
            <h2 style={{ marginTop: 14 }}>Total per adapter (kumulatif)</h2>
            <table>
              <tbody>
                {Object.entries(parse<Record<string, { rx_mb?: number; tx_mb?: number; status?: string; kecepatan_mbps?: string }>>(pc.jaringan, {})).map(
                  ([nama, v]) => (
                    <tr key={nama}>
                      <td className="nama">{nama}</td>
                      <td>{v.status}</td>
                      <td>{v.rx_mb ?? 0} MB ↓</td>
                      <td>{v.tx_mb ?? 0} MB ↑</td>
                    </tr>
                  ),
                )}
              </tbody>
            </table>
          </div>
          <div className="panel">
            <h2>Wi-Fi</h2>
            {wifi ? (
              <div className="kv" style={{ fontSize: 12.5 }}>
                <div>SSID</div>
                <div>{wifi.ssid}</div>
                <div>BSSID</div>
                <div>{wifi.bssid}</div>
                <div>Band</div>
                <div>{wifi.band} · kanal {wifi.channel}</div>
                <div>Frekuensi</div>
                <div>{wifi.freq_mhz} MHz</div>
                <div>Radio</div>
                <div>{wifi.radio}</div>
                <div>Keamanan</div>
                <div>{wifi.auth} · {wifi.cipher}</div>
                <div>Signal</div>
                <div>{wifi.signal}</div>
                <div>Rx / Tx</div>
                <div>{wifi.rx_mbps} / {wifi.tx_mbps} Mbps</div>
                <div>Adapter</div>
                <div style={{ fontSize: 11 }}>{wifi.adapter}</div>
              </div>
            ) : (
              <p style={{ fontSize: 12, color: 'var(--m-muted)' }}>tidak ada koneksi Wi-Fi</p>
            )}
          </div>
        </div>
      )}

      {tab === 'hardware' && <Hardware statik={statik} gpu={gpu} layar={statik.layar} />}

      {tab === 'aplikasi' && (
        <div className="panel">
          <h2>
            Aplikasi terpasang <span className="kanan">{(statik.aplikasi ?? []).length} paket</span>
          </h2>
          <table>
            <thead>
              <tr>
                <th>Nama</th>
                <th>Versi</th>
                <th>Vendor</th>
                <th>Tanggal</th>
              </tr>
            </thead>
            <tbody>
              {(statik.aplikasi ?? []).map((a) => (
                <tr key={`${a.nama}-${a.versi}`}>
                  <td className="nama">{a.nama}</td>
                  <td>{a.versi || '—'}</td>
                  <td className="nama" style={{ color: 'var(--m-muted)' }}>{a.vendor || '—'}</td>
                  <td>{a.tanggal || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function Hardware({
  statik,
  gpu,
  layar,
}: {
  statik: Statik
  gpu: { nama: string; driver?: string; driver_tanggal?: string; vram_gb?: number; w?: number; h?: number; hz?: number; util?: number }[]
  layar?: { device: string; utama: boolean; w: number; h: number; bits: number; nama?: string }[]
}) {
  const s = statik.sistem ?? {}
  const c = statik.cpu_statik ?? {}
  return (
    <div className="grid w2">
      <div className="panel">
        <h2>Sistem</h2>
        <div className="kv" style={{ fontSize: 12.5 }}>
          <div>Host / User</div><div>{s.host} / {s.user}</div>
          <div>Vendor / Model</div><div>{s.vendor} {s.model}</div>
          <div>Motherboard</div><div>{s.board}</div>
          <div>BIOS</div><div>{s.bios} ({s.bios_tanggal})</div>
          <div>OS</div><div>{s.os}</div>
          <div>Versi / Build</div><div>{s.versi_os} · {s.build}</div>
          <div>Arsitektur</div><div>{s.arsitektur}</div>
          <div>Instalasi OS</div><div>{s.instalasi_os}</div>
          <div>RAM total</div><div>{s.ram_total_gb} GB</div>
          <div>Agent</div><div>v{statik.versi_agent}</div>
        </div>
      </div>

      <div className="panel">
        <h2>Prosesor</h2>
        <div className="kv" style={{ fontSize: 12.5 }}>
          <div>Nama</div><div style={{ fontSize: 11 }}>{c.nama}</div>
          <div>Vendor</div><div>{c.vendor}</div>
          <div>Inti / Utas</div><div>{c.inti} / {c.utas}</div>
          <div>Base / Max</div><div>{c.base_mhz} / {c.max_mhz} MHz</div>
          <div>Socket</div><div>{c.socket}</div>
          <div>L2 / L3</div><div>{((c.l2_kb ?? 0) / 1024).toFixed(1)} / {((c.l3_kb ?? 0) / 1024).toFixed(1)} MB</div>
        </div>
      </div>

      <div className="panel">
        <h2>GPU</h2>
        <table>
          <thead>
            <tr><th>Nama</th><th>VRAM</th><th>Driver</th><th>Util</th></tr>
          </thead>
          <tbody>
            {gpu.map((g) => (
              <tr key={g.nama}>
                <td className="nama">{g.nama}</td>
                <td>{g.vram_gb ? `${g.vram_gb} GB` : '—'}</td>
                <td>{g.driver} ({g.driver_tanggal})</td>
                <td>{g.util != null ? `${g.util}%` : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel">
        <h2>Layar</h2>
        <table>
          <thead>
            <tr><th>Device</th><th>Nama</th><th>Resolusi</th><th>Utama</th></tr>
          </thead>
          <tbody>
            {(layar ?? []).map((l) => (
              <tr key={l.device}>
                <td className="nama">{l.device}</td>
                <td className="nama">{l.nama || '—'}</td>
                <td>{l.w}×{l.h} @{l.bits}bit</td>
                <td>{l.utama ? 'ya' : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <h2 style={{ marginTop: 14 }}>Modul RAM</h2>
        <table>
          <thead>
            <tr><th>Slot</th><th>Vendor</th><th>Part</th><th>GB</th><th>Speed</th><th>Volt</th></tr>
          </thead>
          <tbody>
            {(statik.ram_modul ?? []).map((m) => (
              <tr key={m.slot}>
                <td className="nama">{m.slot.replace('Controller', 'C')}</td>
                <td className="nama">{m.vendor}</td>
                <td style={{ fontSize: 10.5 }}>{m.part}</td>
                <td>{m.gb}</td>
                <td>{m.speed_terpasang ?? m.speed}</td>
                <td>{m.volt_mv ? `${(m.volt_mv / 1000).toFixed(2)}V` : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
