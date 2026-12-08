/** Komponen & pembaca data telemetri bersama untuk halaman monitor. */
import type { PcRingkas } from '../lib/monitor'

export function parse<T>(jsonStr: string | undefined, fallback: T): T {
  if (!jsonStr) return fallback
  try {
    return JSON.parse(jsonStr) as T
  } catch {
    return fallback
  }
}

export interface CpuData {
  nama?: string
  beban?: number
  inti?: number
  utas?: number
  tiap_inti?: { i: number; util?: number; mhz?: number; c1?: number; c2?: number; c3?: number }[]
  proses?: number
  utas_total?: number
  handle?: number
  dpc?: number
  interrupt?: number
  c1?: number
  c2?: number
  c3?: number
  perf?: number
  daya_w?: number
  daya_rinci?: Record<string, number>
  suhu_c?: number
}

export interface RamData {
  total_gb?: number
  bebas_gb?: number
  tersedia_gb?: number
  dipakai_gb?: number
  persen?: number
  committed_gb?: number
  commit_limit_gb?: number
  cache_gb?: number
  pool_paged_mb?: number
  pool_nonpaged_mb?: number
  pages_detik?: number
  page_fault_detik?: number
}

export interface Fisik {
  nama: string
  baca_bps?: number
  tulis_bps?: number
  sibuk?: number
  lat_baca_ms?: number
  lat_tulis_ms?: number
  antre?: number
  iops_baca?: number
  iops_tulis?: number
}

export interface Volume {
  nama: string
  label?: string
  fs?: string
  total_gb?: number
  bebas_gb?: number
}

export interface DiskData {
  volume?: Volume[]
  fisik?: Fisik[]
  [drive: string]: unknown
}

export interface GpuData {
  nama: string
  driver?: string
  driver_tanggal?: string
  vram_gb?: number
  w?: number
  h?: number
  hz?: number
  max_hz?: number
  status?: string
  util?: number
}

export interface Adapter {
  nama: string
  rx_bps?: number
  tx_bps?: number
  pkt_rx?: number
  pkt_tx?: number
  err_in?: number
  err_out?: number
  drop?: number
  bandwidth_bps?: number
}

export interface Wifi {
  ssid?: string
  bssid?: string
  state?: string
  band?: string
  channel?: string
  freq_mhz?: number
  radio?: string
  auth?: string
  cipher?: string
  signal?: string
  rx_mbps?: string
  tx_mbps?: string
  adapter?: string
  profile?: string
}

export interface Baterai {
  persen?: number
  status?: string
  ac?: boolean
  tersisa_menit?: number
  tegangan_mv?: number
  laju_isi_mw?: number
  laju_buang_mw?: number
  mengisi?: boolean
  mengosongkan?: boolean
}

export interface Proses {
  nama: string
  mem_mb: number
  jml: number
  ws_mb?: number
  priv_mb?: number
  utas?: number
  handle?: number
  pid?: number
}

export interface Statik {
  sistem?: {
    host?: string
    user?: string
    vendor?: string
    model?: string
    board?: string
    bios?: string
    bios_vendor?: string
    bios_tanggal?: string
    os?: string
    versi_os?: string
    build?: string
    arsitektur?: string
    instalasi_os?: string
    boot?: number
    ram_total_gb?: number
  }
  cpu_statik?: {
    nama?: string
    vendor?: string
    inti?: number
    utas?: number
    base_mhz?: number
    max_mhz?: number
    socket?: string
    l2_kb?: number
    l3_kb?: number
  }
  ram_modul?: {
    slot: string
    bank?: string
    gb?: number
    speed?: number
    speed_terpasang?: number
    vendor?: string
    part?: string
    serial?: string
    tipe?: string
    bentuk?: string
    volt_mv?: number
    ecc?: boolean
  }[]
  layar?: { device: string; utama: boolean; w: number; h: number; bits: number; nama?: string }[]
  aplikasi?: { nama: string; versi?: string; vendor?: string; tanggal?: string }[]
  versi_agent?: string
}

export function baca(pc: PcRingkas) {
  return {
    cpu: parse<CpuData>(pc.cpu, {}),
    ram: parse<RamData>(pc.ram, {}),
    disk: parse<DiskData>(pc.disk, {}),
    gpu: parse<GpuData[]>(pc.gpu, []),
    adapter: parse<Adapter[]>(pc.jaringan_adapter, []),
    wifi: parse<Wifi | null>(pc.wifi, null),
    baterai: parse<Baterai | null>(pc.baterai, null),
    proses: parse<Proses[]>(pc.proses_top, []),
    statik: parse<Statik>(pc.statik, {}),
  }
}

/** Warna metrik: hijau aman, kuning waspada, merah bahaya. */
export function warna(v: number, waspada = 70, bahaya = 90): string {
  if (v >= bahaya) return 'var(--m-bad)'
  if (v >= waspada) return 'var(--m-warn)'
  return 'var(--m-c1)'
}

export function fmtBps(v?: number | null): string {
  if (v === undefined || v === null || !isFinite(v)) return '—'
  if (v < 1024) return `${v.toFixed(0)} B/s`
  if (v < 1024 * 1024) return `${(v / 1024).toFixed(1)} KB/s`
  return `${(v / 1024 / 1024).toFixed(1)} MB/s`
}

export function fmtMb(v?: number | null): string {
  if (v === undefined || v === null || !isFinite(v)) return '—'
  if (v < 1024) return `${v.toFixed(0)} MB`
  return `${(v / 1024).toFixed(1)} GB`
}

export function fmtJam(v?: number | string | null): string {
  if (v === undefined || v === null || v === '') return '—'
  const x = typeof v === 'string' ? parseFloat(v) : v
  if (!isFinite(x)) return '—'
  const j = Math.floor(x)
  const m = Math.round((x - j) * 60)
  return m > 0 ? `${j} j ${m} mnt` : `${j} jam`
}

export function umur(detik: number): string {
  if (detik < 60) return `${detik} dtk lalu`
  if (detik < 3600) return `${Math.floor(detik / 60)} mnt lalu`
  if (detik < 86400) return `${Math.floor(detik / 3600)} jam lalu`
  return `${Math.floor(detik / 86400)} hari lalu`
}
