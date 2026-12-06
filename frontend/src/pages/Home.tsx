import { useQuery } from '@tanstack/react-query'

import { api } from '../lib/api'

export default function Home() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['health'],
    queryFn: () => api<{ status: string; app: string; env: string }>('/health'),
  })
  return (
    <section>
      <h1 className="text-2xl font-bold">Prioritas Perbaikan Komputer Laboratorium</h1>
      <p className="mt-2 text-slate-600">Sistem pendukung keputusan Weighted Product dengan prediksi kelas prioritas.</p>
      <div className="mt-6 inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm">
        <span className={`h-2.5 w-2.5 rounded-full ${isError ? 'bg-red-500' : isLoading ? 'bg-amber-400' : 'bg-emerald-500'}`} />
        {isLoading ? 'Menghubungi backend...' : isError ? 'Backend belum berjalan' : `Backend ${data?.status} (${data?.env})`}
      </div>
    </section>
  )
}
