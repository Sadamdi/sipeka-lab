import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'

import { usePeriode } from '../components/PilihPeriode'
import { Rumus } from '../components/Rumus'
import { input, Judul, KelasTag, Kosong, Memuat, Pesan, Tabel, Tombol } from '../components/ui'
import { kirimJson, unduh } from '../lib/api'
import { type Saya, useAksi, useAmbil } from '../lib/data'
import { desimal } from '../lib/rumus'

type Hasil = { bobot: Record<string, number>; data: { peringkat: number; unit_id: number; nama: string; lab: string; s: number; v: number; kelas: string }[] }
type Rinci = { s: number; v: number; rincian: { kode: string; nilai: number; pangkat: number }[] }

export default function Peringkat() {
  const { peran } = useOutletContext<Saya>()
  const { periode, pilih } = usePeriode()
  const [rinci, setRinci] = useState<{ id: number; nama: string }>()
  const [lab, setLab] = useState('')
  const [kelas, setKelas] = useState('')
  const hasil = useAmbil<Hasil>(`/periode/${periode?.id}/hasil`, !!periode)
  const detail = useAmbil<Rinci>(`/periode/${periode?.id}/hasil/${rinci?.id}`, !!periode && !!rinci)
  const hitung = useAksi(() => kirimJson<{ dihitung: number }>('POST', `/periode/${periode!.id}/hitung`))
  const ekspor = useAksi(() => unduh(`/periode/${periode!.id}/laporan`, `peringkat_periode_${periode!.id}.xlsx`))
  const baris = hasil.data?.data ?? []
  const labs = [...new Set(baris.map((d) => d.lab))].sort()
  const tampil = baris.filter((d) => (!lab || d.lab === lab) && (!kelas || d.kelas === kelas))

  return (
    <section>
      <style>{`
        @page { size: A4 landscape; margin: 12mm; }
        @media print {
          aside, nav { display: none !important; }
          main { padding: 0 !important; }
          .tidak-dicetak { display: none !important; }
          .overflow-x-auto { overflow: visible !important; }
          tr { break-inside: avoid; }
          thead { display: table-header-group; }
        }
      `}</style>
      <h1 className="mb-3 hidden text-xl font-bold print:block">Laporan peringkat Weighted Product: {periode?.nama ?? ''}</h1>
      <Judul teks="Peringkat Weighted Product">
        <span className="tidak-dicetak">{pilih}</span>
        <select aria-label="Lab peringkat" className={`${input} tidak-dicetak`} value={lab} onChange={(e) => setLab(e.target.value)}>
          <option value="">Semua lab</option>
          {labs.map((l) => <option key={l}>{l}</option>)}
        </select>
        <select aria-label="Kelas prioritas" className={`${input} tidak-dicetak`} value={kelas} onChange={(e) => setKelas(e.target.value)}>
          <option value="">Semua kelas</option>
          {['tinggi', 'sedang', 'rendah'].map((k) => <option key={k}>{k}</option>)}
        </select>
        {peran !== 'pimpinan' && <Tombol className="tidak-dicetak" disabled={!periode || hitung.isPending} onClick={() => hitung.mutate()}>Hitung</Tombol>}
        {peran !== 'penilai' && <Tombol jenis="sekunder" className="tidak-dicetak" disabled={!baris.length} onClick={() => ekspor.mutate()}>Unduh Excel</Tombol>}
        {peran !== 'penilai' && <Tombol jenis="sekunder" className="tidak-dicetak" disabled={!tampil.length} onClick={() => window.print()}>Cetak / Simpan PDF</Tombol>}
      </Judul>
      <Pesan galat={hasil.error ?? hitung.error ?? ekspor.error} sukses={hitung.data ? `${hitung.data.dihitung} unit dihitung.` : ''} />
      {hasil.data && <p className="mb-2 text-sm text-slate-600">Bobot ternormalisasi: {Object.entries(hasil.data.bobot).map(([k, w]) => `${k} ${w.toFixed(2).replace('.', ',')}`).join(', ')}</p>}
      {!!baris.length && <p className="mb-2 text-sm text-slate-600 tidak-dicetak">Menampilkan {tampil.length} dari {baris.length} unit.</p>}
      {rinci && detail.data && (
        <div className="mb-4 rounded-lg border border-slate-200 bg-white p-4 text-sm">
          <h2 className="font-semibold">Rincian {rinci.nama}</h2>
          <Rumus
            judul="Vektor S: nilai tiap kriteria dipangkatkan bobotnya (kriteria cost berpangkat negatif)"
            tex={`S = ${detail.data.rincian.map((r) => `${r.nilai}^{${r.pangkat < 0 ? '-' : ''}${desimal(Math.abs(r.pangkat), 2)}}`).join(' \\times ')} = ${desimal(detail.data.s, 6)}`}
          />
          <Rumus
            judul="Vektor V: S unit ini dibagi jumlah S semua unit"
            tex={`V = \\dfrac{S}{\\sum_{k=1}^{n} S_k} = ${desimal(detail.data.v, 6)}`}
          />
        </div>
      )}
      <Tabel kepala={['Peringkat', 'Unit', 'Lab', 'S', 'V', 'Kelas', '']}>
        {tampil.map((d) => (
          <tr key={d.unit_id}>
            <td className="angka font-medium">{d.peringkat}</td><td>{d.nama}</td><td>{d.lab}</td><td className="angka">{d.s.toFixed(4).replace('.', ',')}</td><td className="angka">{d.v.toFixed(5).replace('.', ',')}</td>
            <td><KelasTag kelas={d.kelas} /></td>
            <td><Tombol jenis="sekunder" className="tidak-dicetak" onClick={() => setRinci({ id: d.unit_id, nama: d.nama })}>Rincian</Tombol></td>
          </tr>
        ))}
      </Tabel>
      {hasil.isLoading && <Memuat />}
      {!hasil.isLoading && !baris.length && !hasil.error && <Kosong judul="Periode ini belum punya peringkat." langkah="Pastikan semua unit sudah dinilai di Input Penilaian, lalu tekan Hitung." />}
    </section>
  )
}
