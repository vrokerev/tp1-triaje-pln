import { useEffect, useState } from 'react'
import { authRequest } from './auth-api'

type Metrics = { analyses: { total: number; by_request_status: Record<string, number>; by_inference_status: Record<string, number> }; users: { total: number; active: number; inactive: number; by_role: Record<string, number> } }
type Event = { id: string; action: string; entity_type: string; user_email?: string | null; created_at: string; details: Record<string, unknown> }
export default function AdminOperationalPanel() {
  const [metrics, setMetrics] = useState<Metrics | null>(null); const [events, setEvents] = useState<Event[]>([]); const [error, setError] = useState(''); const [loading, setLoading] = useState(true)
  useEffect(() => { void Promise.all([authRequest<Metrics>('/users/metrics'), authRequest<Event[]>('/users/audit')]).then(([m, a]) => {
    if (!m || typeof m !== 'object' || !('analyses' in m) || !('users' in m)) return
    setMetrics(m); setEvents(Array.isArray(a) ? a : [])
  }).catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'No se pudo consultar la información administrativa.')).finally(() => setLoading(false)) }, [])
  if (loading) return <section className="admin-panel"><p role="status">Cargando métricas y auditoría…</p></section>
  if (error) return <section className="admin-panel"><p role="alert" className="admin-error">{error}</p></section>
  if (!metrics) return null
  return <><section className="admin-panel" aria-labelledby="metrics-title"><h2 id="metrics-title">Métricas operativas</h2><div className="workspace-links"><span>Total de análisis: {metrics.analyses.total}</span><span>Usuarios: {metrics.users.total}</span><span>Activas: {metrics.users.active}</span><span>Inactivas: {metrics.users.inactive}</span></div><h3>Estados técnicos de análisis</h3><ul>{Object.entries(metrics.analyses.by_request_status).map(([key, value]) => <li key={key}>{key}: {value}</li>)}</ul><h3>Estados de transporte PLN</h3><ul>{Object.entries(metrics.analyses.by_inference_status).map(([key, value]) => <li key={key}>{key}: {value}</li>)}</ul></section><section className="admin-panel" aria-labelledby="audit-title"><h2 id="audit-title">Auditoría administrativa</h2>{!events.length ? <p role="status">No hay eventos de auditoría registrados.</p> : <ol>{events.map(event => <li key={event.id}><strong>{event.action}</strong> · {event.entity_type} · {event.user_email ?? 'Sistema'} · {new Date(event.created_at).toLocaleString('es-PE')}</li>)}</ol>}</section></>
}
