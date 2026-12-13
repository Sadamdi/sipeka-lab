import type { ButtonHTMLAttributes, ReactNode } from 'react'

export const input =
  'rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-500 transition-colors hover:border-slate-400 focus-visible:border-brand-600 disabled:bg-slate-100 disabled:text-slate-500'

/** Kelas prioritas selalu ditulis sebagai teks, warna hanya penegas. */
export const WARNA: Record<string, string> = {
  tinggi: 'bg-red-100 text-red-900 border border-red-300',
  sedang: 'bg-amber-100 text-amber-950 border border-amber-300',
  rendah: 'bg-emerald-100 text-emerald-900 border border-emerald-300',
}

export function Tombol({
  jenis = 'utama',
  className = '',
  ...p
}: ButtonHTMLAttributes<HTMLButtonElement> & { jenis?: 'utama' | 'sekunder' | 'bahaya' }) {
  const gaya = {
    utama: 'bg-brand-700 text-white hover:bg-brand-800 active:bg-brand-800 border border-brand-700',
    sekunder: 'border border-slate-300 bg-white text-slate-800 hover:bg-slate-100 active:bg-slate-200',
    bahaya: 'border border-red-700 bg-white text-red-800 hover:bg-red-50 active:bg-red-100',
  }[jenis]
  return (
    <button
      type="button"
      {...p}
      className={`min-h-9 rounded-md px-3.5 py-1.5 text-sm font-medium transition-colors disabled:border-slate-200 disabled:bg-slate-100 disabled:text-slate-500 ${gaya} ${className}`}
    />
  )
}

export function Judul({ teks, children, catatan }: { teks: string; children?: ReactNode; catatan?: string }) {
  return (
    <header className="mb-6 border-b border-slate-300 pb-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">{teks}</h1>
        <div className="tidak-dicetak flex flex-wrap gap-2">{children}</div>
      </div>
      {catatan && <p className="mt-1 max-w-2xl text-sm text-slate-600">{catatan}</p>}
    </header>
  )
}

export function Pesan({ galat, sukses }: { galat?: Error | null; sukses?: string }) {
  if (galat)
    return (
      <p role="alert" className="my-2 rounded-md border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-800">
        {galat.message}
      </p>
    )
  return sukses ? (
    <p role="status" className="my-2 rounded-md border border-emerald-300 bg-emerald-50 px-3 py-2 text-sm text-emerald-900">
      {sukses}
    </p>
  ) : null
}

/** Tag aset: motif identitas SiPeKa. Kode aset selalu mono dalam kotak bergaris. */
export function KodeAset({ kode }: { kode: string }) {
  return <span className="angka inline-block rounded-sm border border-slate-400 bg-white px-1.5 py-px text-[13px] text-slate-800">{kode}</span>
}

export function KelasTag({ kelas }: { kelas: string }) {
  return <span className={`inline-block rounded-sm px-2 py-0.5 text-[13px] font-medium ${WARNA[kelas] ?? 'border border-slate-300 bg-slate-100'}`}>{kelas}</span>
}

export function Memuat({ teks = 'Memuat data dari server...' }: { teks?: string }) {
  return (
    <p role="status" className="rounded-md border border-dashed border-slate-300 px-4 py-6 text-sm text-slate-600">
      {teks}
    </p>
  )
}

/** Keadaan kosong: sebut sebabnya dan satu langkah berikutnya. */
export function Kosong({ judul, langkah }: { judul: string; langkah?: ReactNode }) {
  return (
    <div className="rounded-md border border-dashed border-slate-300 bg-white px-4 py-6 text-sm">
      <p className="font-medium text-slate-800">{judul}</p>
      {langkah && <p className="mt-1 text-slate-600">{langkah}</p>}
    </div>
  )
}

/** tetap: kolom pertama menempel saat tabel digeser ke samping (layar sempit). */
export function Tabel({ kepala, children, tetap }: { kepala: string[]; children: ReactNode; tetap?: boolean }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-300 bg-white">
      <table className={`w-full text-left text-sm [&_td]:border-t [&_td]:border-slate-200 [&_td]:px-3 [&_td]:py-2 [&_th]:px-3 [&_th]:py-2.5 [&_tbody_tr:hover]:bg-slate-50 ${tetap ? '[&_td:first-child]:sticky [&_td:first-child]:left-0 [&_td:first-child]:z-10 [&_td:first-child]:border-r [&_td:first-child]:bg-white [&_th:first-child]:sticky [&_th:first-child]:left-0 [&_th:first-child]:z-10 [&_th:first-child]:border-r [&_th:first-child]:bg-slate-100' : ''}`}>
        <thead className="bg-slate-100 text-xs font-semibold tracking-wide text-slate-700">
          <tr>
            {kepala.map((k) => (
              <th key={k} scope="col">
                {k}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  )
}
