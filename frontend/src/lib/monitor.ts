/** Endpoint monitor: telemetri live per PC (khusus admin). */
import { api, ApiError } from './api'

const BASE = '/api'

export interface PcRingkas {
  pc_id: string
  host: string
  user: string
  ip: string
  waktu: number
  online: boolean
  cpu: string
  ram: string
  disk: string
  gpu: string
  uptime_jam: string
  proses_top: string
  jaringan: string
  jaringan_adapter: string
  wifi: string
  baterai: string
  suhu: string
  statik: string
  statik_waktu: number
  jam_nyala_minggu: string
  versi_agent: string
  tugas: string
}

export interface PcDetail extends PcRingkas {
  scan: Record<string, string> | null
}

export interface Statistik {
  total: number
  online: number
  offline: number
}

export function daftarPc(adminToken: string) {
  return api<{ pcs: PcRingkas[]; online_batas: number }>(
    `/monitor/pcs?token=${encodeURIComponent(adminToken)}`,
  )
}

export function statistik(adminToken: string) {
  return api<Statistik>(`/monitor/statistik?token=${encodeURIComponent(adminToken)}`)
}

export function detailPc(adminToken: string, pcId: string) {
  return api<PcDetail>(`/monitor/pc/${encodeURIComponent(pcId)}?token=${encodeURIComponent(adminToken)}`)
}

export interface TitikRiwayat {
  t: number
  cpu: string
  ram: string
  disk: string
  suhu?: string
  daya?: string
  rx?: string
  tx?: string
  disk_r?: string
  disk_w?: string
}

export function riwayatPc(adminToken: string, pcId: string) {
  return api<{ titik: TitikRiwayat[] }>(
    `/monitor/riwayat/${encodeURIComponent(pcId)}?token=${encodeURIComponent(adminToken)}`,
  )
}

export function hapusPc(adminToken: string, pcId: string) {
  return api<{ ok: boolean }>(`/monitor/pc/${encodeURIComponent(pcId)}?token=${encodeURIComponent(adminToken)}`, {
    method: 'DELETE',
  })
}

export async function loginDashboard(user: string, password: string): Promise<string> {
  const res = await fetch(`${BASE}/monitor/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user, password }),
  })
  if (!res.ok) throw new ApiError(res.status, await res.text())
  const d = (await res.json()) as { token: string }
  return d.token
}
