/** Pembungkus fetch ke backend. Semua pemanggilan API lewat sini. */
const BASE = '/api'

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function kirim(path: string, init?: RequestInit): Promise<Response> {
  const token = localStorage.getItem('token')
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...init?.headers,
    },
  })
  if (!res.ok) {
    const isi = await res.json().catch(() => null)
    const pesan = typeof isi?.detail === 'string' ? isi.detail : `Galat ${res.status}`
    if (res.status === 401 && token) {
      localStorage.removeItem('token')
      location.assign('/login')
    }
    throw new ApiError(res.status, pesan)
  }
  return res
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await kirim(path, init)
  return (res.status === 204 ? undefined : await res.json()) as T
}

export const kirimJson = <T,>(method: string, path: string, body?: unknown) =>
  api<T>(path, { method, body: body === undefined ? undefined : JSON.stringify(body) })

export async function unduh(path: string, nama: string) {
  const url = URL.createObjectURL(await (await kirim(path)).blob())
  const a = document.createElement('a')
  a.href = url
  a.download = nama
  a.click()
  URL.revokeObjectURL(url)
}

/** Unggah satu berkas (multipart). Kolom form bernama "berkas". */
export function unggahBerkas<T>(path: string, berkas: File) {
  const isi = new FormData()
  isi.append('berkas', berkas)
  return api<T>(path, { method: 'POST', body: isi })
}
