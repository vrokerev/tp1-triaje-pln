export type ConnectionState = 'checking' | 'ready' | 'api-only' | 'offline'

export async function checkConnection(signal?: AbortSignal): Promise<ConnectionState> {
  const base = import.meta.env.VITE_API_BASE_URL.replace(/\/$/, '')
  const requestSignal = signal ? AbortSignal.any([signal, AbortSignal.timeout(6000)]) : AbortSignal.timeout(6000)
  try {
    const response = await fetch(`${base}/health`, { signal: requestSignal })
    if (!response.ok) return 'offline'
    const health: unknown = await response.json()
    if (typeof health !== 'object' || health === null || !('status' in health) || health.status !== 'ok') return 'offline'
    const readiness = await fetch(`${base}/health/ready`, { signal: requestSignal })
    if (!readiness.ok) return 'api-only'
    const data: unknown = await readiness.json()
    return typeof data === 'object' && data !== null && 'status' in data && data.status === 'ready' ? 'ready' : 'api-only'
  } catch {
    return 'offline'
  }
}
