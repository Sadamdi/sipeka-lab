import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './api'

export type Peran = 'admin' | 'penilai' | 'pimpinan'
export type Saya = { id: number; username: string; nama: string; peran: Peran }
export type Kriteria = { id: number; kode: string; nama: string; jenis: 'benefit' | 'cost'; bobot: number; aktif: boolean }
export type Unit = { id: number; kode_aset: string; nama: string; lab: string; model: string; spesifikasi: string; tahun_pengadaan: number | null; aktif: boolean }
export type Periode = { id: number; nama: string; terkunci: boolean }
export type Model = {
  id: number; model: string; split: string; random_state: number; akurasi: number
  kelas: string[]; confusion: number[][]; precision: number[]; recall: number[]; f1: number[]
  kriteria: string[]; n_latih: number; n_uji: number
}

export const useAmbil = <T,>(path: string, aktif = true) =>
  useQuery({ queryKey: [path], queryFn: () => api<T>(path), enabled: aktif, retry: false })

/** Mutasi yang menyegarkan semua data setelah berhasil. */
export function useAksi<A = void, R = unknown>(fn: (a: A) => Promise<R>) {
  const qc = useQueryClient()
  return useMutation({ mutationFn: fn, onSuccess: () => qc.invalidateQueries() })
}

export const useSaya = () => useAmbil<Saya>('/auth/saya', !!localStorage.getItem('token'))
