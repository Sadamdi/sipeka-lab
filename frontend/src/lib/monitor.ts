/** Endpoint monitor: telemetri live per PC (khusus admin). */
import { api } from './api'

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

export function hapusPc(adminToken: string, pcId: string) {
  return api<{ ok: boolean }>(`/monitor/pc/${encodeURIComponent(pcId)}?token=${encodeURIComponent(adminToken)}`, {
    method: 'DELETE',
  })
}
