export type Role = 'VERIFIER' | 'SUPERVISOR' | 'ADMIN'
export interface Identity {
  id: string
  email: string
  role: Role
  role_label: string
  destination: string
  is_demo: boolean
}
export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}
export async function authRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${import.meta.env.VITE_API_BASE_URL}/api/v1${path}`, {
    ...init, credentials: 'include', cache: 'no-store', signal: init.signal ?? AbortSignal.timeout(10000),
    headers: { ...(init.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...init.headers },
  })
  if (!response.ok) {
    if (response.status === 409 || (path === '/contents/file' && [413, 415, 422, 503].includes(response.status))) {
      const data = await response.json().catch(() => ({})) as { detail?: unknown }
      throw new ApiError(409, typeof data.detail === 'string' && data.detail.length <= 240 ? data.detail : 'El cambio no se pudo aplicar. Actualice la lista.')
    }
    const message = response.status === 401 ? 'Correo o contraseña incorrectos' :
      response.status === 403 ? 'No tiene permiso para acceder a esta área' :
      response.status === 429 ? 'Demasiados intentos. Espere un minuto.' :
      response.status === 422 ? 'Revise los campos obligatorios y su formato' : 'No se pudo completar la solicitud. Inténtelo nuevamente.'
    throw new ApiError(response.status, message)
  }
  return response.status === 204 ? undefined as T : await response.json() as T
}
