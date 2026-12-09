import { useState } from 'react'

import { type Periode, useAmbil } from '../lib/data'
import { input } from './ui'

export function usePeriode() {
  const { data = [] } = useAmbil<Periode[]>('/periode')
  const [dipilih, setDipilih] = useState<number>()
  const periode = data.find((p) => p.id === dipilih) ?? data.at(-1)
  const pilih = (
    <select aria-label="Periode" className={input} value={periode?.id ?? ''} onChange={(e) => setDipilih(Number(e.target.value))}>
      {!data.length && <option value="">Belum ada periode</option>}
      {data.map((p) => <option key={p.id} value={p.id}>{p.nama}{p.terkunci ? ' (terkunci)' : ''}</option>)}
    </select>
  )
  return { periode, pilih }
}
