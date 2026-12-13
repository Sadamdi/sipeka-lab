import 'katex/dist/katex.min.css'
// Saat rumus diblok dan disalin (Ctrl+C), yang masuk papan klip adalah kode LaTeX-nya.
import 'katex/contrib/copy-tex'
import katex from 'katex'
import { useMemo, useState } from 'react'

/** Rumus dirender KaTeX. Tombol "Salin LaTeX" dan salin biasa sama-sama menghasilkan kode LaTeX. */
export function Rumus({ tex, judul }: { tex: string; judul?: string }) {
  const html = useMemo(
    () => katex.renderToString(tex, { displayMode: true, throwOnError: false, output: 'htmlAndMathml' }),
    [tex],
  )
  const [status, setStatus] = useState<'' | 'ok' | 'gagal'>('')

  async function salin() {
    try {
      await navigator.clipboard.writeText(tex)
      setStatus('ok')
    } catch {
      setStatus('gagal')
    }
    setTimeout(() => setStatus(''), 2000)
  }

  return (
    <figure className="my-3 rounded-md border border-slate-300 bg-white px-3 py-2">
      {judul && <figcaption className="text-xs font-medium text-slate-600">{judul}</figcaption>}
      <div className="overflow-x-auto py-1" dangerouslySetInnerHTML={{ __html: html }} />
      <div className="tidak-dicetak flex items-center gap-3 border-t border-slate-200 pt-2">
        <button
          type="button"
          onClick={salin}
          className="min-h-8 rounded-md border border-slate-300 px-2.5 text-xs font-medium text-slate-800 hover:bg-slate-100"
        >
          Salin LaTeX
        </button>
        <span role="status" className="text-xs text-slate-700">
          {status === 'ok' && 'Kode LaTeX tersalin.'}
          {status === 'gagal' && 'Gagal menyalin. Blok rumus lalu tekan Ctrl+C.'}
        </span>
      </div>
    </figure>
  )
}
