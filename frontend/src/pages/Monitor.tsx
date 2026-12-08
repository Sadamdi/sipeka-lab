import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { daftarPc, hapusPc, loginDashboard, statistik, type PcRingkas } from '../lib/monitor'
import { baca, fmtJam, umur, warna } from '../lib/telemetri'

const ADMIN_KEY = 'monitor_admin_token'

function Bar({ nilai, label, kanan }: { nilai: number; label: string; kanan?: string }) {
  return (
    <div>
      <div className="barrow">
        <span>{label}</span>
        <b>{kanan ?? `${nilai.toFixed(0)}%`}</b>
      </div>
      <div className="bar">
        <i style={{ width: `${Math.min(100, Math.max(0, nilai))}%`, background: warna(nilai) }} />
      </div>
    </div>
  )
}

function KartuPc({ pc, onBuka, onHapus }: { pc: PcRingkas; onBuka: () => void; onHapus: () => void }) {
  const { cpu, ram, disk, gpu, adapter, wifi } = baca(pc)
  const pakaiRam = ram.persen ?? (ram.total_gb ? ((ram.total_gb - (ram.tersedia_gb ?? ram.bebas_gb ?? 0)) / ram.total_gb) * 100 : 0)
  const volC = (disk.volume ?? []).find((v) => v.nama?.startsWith('C'))
  const pakaiDisk = volC?.total_gb ? ((volC.total_gb - (volC.bebas_gb ?? 0)) / volC.total_gb) * 100 : 0
  const rx = adapter.reduce((a, b) => a + (b.rx_bps ?? 0), 0)
  const tx = adapter.reduce((a, b) => a + (b.tx_bps ?? 0), 0)
  const umurDetik = Math.max(0, Math.floor(Date.now() / 1000) - (pc.waktu || 0))

  return (
    <div className="panel">
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
        <div style={{ minWidth: 0, flex: 1 }}>
          <div style={{ fontWeight: 600, fontSize: 15, display: 'flex', alignItems: 'center', gap: 7 }}>
            <span className={`dot ${pc.online ? 'ok' : 'bad'}`} />
            <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {pc.host || pc.pc_id.slice(0, 10)}
            </span>
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--m-muted)', marginTop: 2 }}>
            {pc.user || '—'} · <span className="angka">{pc.ip || 'IP ?'}</span>
          </div>
        </div>
        <span className={`chip ${pc.online ? 'ok' : 'bad'}`}>{pc.online ? 'LIVE' : 'offline'}</span>
      </div>

      <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, margin: '10px 0 2px' }}>
        <div className="big" style={{ color: warna(cpu.beban ?? 0) }}>
          {(cpu.beban ?? 0).toFixed(0)}
          <small>% CPU</small>
        </div>
        <div className="big" style={{ color: warna(pakaiRam), fontSize: 20 }}>
          {pakaiRam.toFixed(0)}
          <small>% RAM</small>
        </div>
      </div>

      <Bar nilai={pakaiRam} label="RAM" kanan={`${(ram.dipakai_gb ?? 0).toFixed(1)} / ${ram.total_gb ?? '?'} GB`} />
      <Bar nilai={pakaiDisk} label="Disk C" kanan={volC ? `${volC.bebas_gb ?? '?'} GB bebas` : '—'} />

      <div className="kv" style={{ marginTop: 10, fontSize: 12 }}>
        <div>Jaringan</div>
        <div>
          ↓{rx > 0 ? (rx / 1024).toFixed(0) : 0} ↑{tx > 0 ? (tx / 1024).toFixed(0) : 0} KB/s
        </div>
        <div>Wi-Fi</div>
        <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {wifi?.ssid ?? '—'} {wifi?.signal ? `(${wifi.signal})` : ''}
        </div>
        <div>Uptime</div>
        <div>{fmtJam(pc.uptime_jam)}</div>
        <div>GPU</div>
        <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {gpu.length > 0 ? gpu.map((g) => g.nama.replace(/\(R\)|NVIDIA |GeForce /g, '')).join(' + ') : '—'}
        </div>
        <div>Terakhir</div>
        <div style={{ color: pc.online ? 'var(--m-ok)' : 'var(--m-muted)' }}>{umur(umurDetik)}</div>
      </div>

      <div style={{ display: 'flex', gap: 6, marginTop: 10, justifyContent: 'flex-end' }}>
        <button className="btn sm" onClick={onBuka}>
          Detail
        </button>
        <button className="btn sm danger" onClick={onHapus}>
          Hapus
        </button>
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
  const st = useQuery({
    queryKey: ['monitor-stat', adminToken],
    queryFn: () => statistik(adminToken),
    enabled: siap,
    refetchInterval: 5000,
  })
  const pcs = useQuery({
    queryKey: ['monitor-pcs', adminToken],
    queryFn: () => daftarPc(adminToken),
    enabled: siap,
    refetchInterval: 5000,
  })

  if (!siap) {
    return (
      <div className="mon">
        <div className="panel" style={{ maxWidth: 420 }}>
          <h2>Monitor Lab — Login Admin</h2>
          <p style={{ fontSize: 13, color: 'var(--m-muted)' }}>Masukkan password dashboard admin.</p>
          <form
            style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 12 }}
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
              className="filter"
              style={{ width: '100%' }}
              value={isiToken}
              onChange={(e) => {
                setIsiToken(e.target.value)
                setLoginGagal(false)
              }}
              placeholder="Password admin"
              type="password"
            />
            {loginGagal && <p style={{ fontSize: 12, color: 'var(--m-bad)', margin: 0 }}>Password salah.</p>}
            <button className="btn accent">Masuk</button>
          </form>
        </div>
      </div>
    )
  }

  const semua = pcs.data?.pcs ?? []
  const terfilter = semua.filter((p) => {
    if (saring === 'online' && !p.online) return false
    if (saring === 'offline' && p.online) return false
    if (cari) {
      const t = `${p.host} ${p.user} ${p.ip}`.toLowerCase()
      if (!t.includes(cari.toLowerCase())) return false
    }
    return true
  })

  return (
    <div className="mon">
      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10, marginBottom: 14 }}>
        <h1 style={{ fontSize: 17, margin: 0, fontWeight: 600 }}>Monitor Lab</h1>
        <span className="chip">
          Total <b className="angka" style={{ color: 'var(--m-text)' }}>{st.data?.total ?? '…'}</b>
        </span>
        <span className="chip ok">
          <span className="dot ok" style={{ marginRight: 0 }} /> Online{' '}
          <b className="angka" style={{ color: 'var(--m-ok)' }}>{st.data?.online ?? '…'}</b>
        </span>
        <span className="chip bad">
          Offline <b className="angka" style={{ color: 'var(--m-bad)' }}>{st.data?.offline ?? '…'}</b>
        </span>
        <div style={{ flex: 1 }} />
        <button
          className="btn sm"
          onClick={() => {
            localStorage.removeItem(ADMIN_KEY)
            setAdminToken('')
          }}
        >
          keluar
        </button>
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8, marginBottom: 14 }}>
        <input
          className="filter"
          value={cari}
          onChange={(e) => setCari(e.target.value)}
          placeholder="Cari host / user / IP..."
        />
        <div className="seg">
          {(['semua', 'online', 'offline'] as const).map((s) => (
            <button key={s} className={saring === s ? 'on' : ''} onClick={() => setSaring(s)}>
              {s}
            </button>
          ))}
        </div>
        {pcs.isFetching && <span style={{ fontSize: 11.5, color: 'var(--m-muted)' }}>memuat…</span>}
      </div>

      {pcs.isError && (
        <div className="panel" style={{ borderColor: 'var(--m-bad)', marginBottom: 14 }}>
          <span style={{ fontSize: 13, color: 'var(--m-bad)' }}>Gagal mengambil data. Token mungkin salah.</span>{' '}
          <button
            className="btn sm"
            onClick={() => {
              localStorage.removeItem(ADMIN_KEY)
              setAdminToken('')
            }}
          >
            ganti token
          </button>
        </div>
      )}

      <div className="grid">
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
        <p style={{ marginTop: 28, fontSize: 13, color: 'var(--m-muted)' }}>
          Belum ada PC. Jalankan <code style={{ background: 'var(--m-panel2)', padding: '2px 5px', borderRadius: 4 }}>AGENT_PASANG.bat</code> di
          PC lab — PC baru muncul otomatis di sini.
        </p>
      )}

      <p style={{ marginTop: 22, fontSize: 11.5, color: 'var(--m-muted)' }}>
        Data live diperbarui tiap 5 detik · detail tiap 1 detik · statik (hardware/aplikasi) tiap ±5 menit
      </p>
    </div>
  )
}
