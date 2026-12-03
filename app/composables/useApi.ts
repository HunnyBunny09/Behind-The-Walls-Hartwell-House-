// Every request goes to the same origin (/api is proxied to FastAPI by Nuxt),
// so the HttpOnly session cookie is sent automatically.

export class ApiError extends Error {
  status: number
  code: string
  fields: Record<string, string>

  constructor(status: number, message: string, code = 'error', fields: Record<string, string> = {}) {
    super(message)
    this.status = status
    this.code = code
    this.fields = fields
  }
}

type Method = 'GET' | 'POST' | 'PATCH' | 'DELETE'

export const api = async <T>(path: string, options: { method?: Method; body?: unknown; query?: Record<string, string> } = {}) => {
  try {
    return await $fetch<T>(`/api${path}`, {
      method: options.method || 'GET',
      body: options.body as Record<string, unknown> | undefined,
      query: options.query,
      credentials: 'same-origin',
      headers: { 'X-Requested-With': 'hartwell' }
    })
  } catch (err: unknown) {
    const e = err as { status?: number; statusCode?: number; data?: { detail?: string; code?: string; fields?: Record<string, string> } }
    const status = e?.status || e?.statusCode || 0
    if (!status) {
      throw new ApiError(0, 'The house is silent — the server cannot be reached. Is the API running?', 'network')
    }
    throw new ApiError(
      status,
      e?.data?.detail || 'Something went wrong in the walls. Try again.',
      e?.data?.code || 'error',
      e?.data?.fields || {}
    )
  }
}

export const useApi = () => ({ api, ApiError })
