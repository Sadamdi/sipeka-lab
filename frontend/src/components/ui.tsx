import type { ButtonHTMLAttributes, ReactNode } from 'react'

export const input = 'rounded-md border border-slate-300 bg-white px-3 py-2 text-sm'
export const WARNA: Record<string, string> = { tinggi: 'bg-red-100 text-red-800', sedang: 'bg-amber-100 text-amber-900', rendah: 'bg-emerald-100 text-emerald-800' }

export function Tombol({ jenis = 'utama', className = '', ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { jenis?: 'utama' | 'sekunder' }) {
  const gaya = jenis === 'utama' ? 'bg-brand-600 text-white hover:bg-brand-700' : 'border border-slate-300 bg-white hover:bg-slate-100'
  return <button type="button" {...p} className={`rounded-md px-3 py-2 text-sm font-medium disabled:opacity-50 ${gaya} ${className}`} />
}

export function Judul({ teks, children }: { teks: string; children?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-2xl font-bold">{teks}</h1>
      <div className="flex flex-wrap gap-2">{children}</div>
    </div>
  )
}

export function Pesan({ galat, sukses }: { galat?: Error | null; sukses?: string }) {
  if (galat) return <p role="alert" className="my-2 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{galat.message}</p>
  return sukses ? <p className="my-2 rounded-md bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{sukses}</p> : null
}

export function Tabel({ kepala, children }: { kepala: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
      <table className="w-full text-left text-sm [&_td]:border-t [&_td]:border-slate-100 [&_td]:px-3 [&_td]:py-2 [&_th]:px-3 [&_th]:py-2">
        <thead className="bg-slate-50 text-slate-600">
          <tr>{kepala.map((k) => <th key={k}>{k}</th>)}</tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  )
}
