export default function Placeholder({ title, owner }: { title: string; owner: string }) {
  return (
    <section>
      <h1 className="text-2xl font-bold">{title}</h1>
      <p className="mt-2 text-slate-600">Halaman ini belum dikerjakan. Penanggung jawab: {owner}.</p>
    </section>
  )
}
