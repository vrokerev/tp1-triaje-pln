import { useEffect, useState } from 'react'
import { authRequest } from './auth-api'

type Event = { reference_id: string; event_type: string; action: string; source: string; actor_email?: string | null; created_at: string; details?: Record<string, unknown> }
const labels: Record<string, string> = { SYSTEM: 'Automático', AUTOMATIC_RESULT: 'Resultado automático', HUMAN_DECISION: 'Decisión humana', EXPLANATION_REVIEW: 'Revisión de explicación', FEEDBACK: 'Feedback', FEEDBACK_RESPONSE: 'Respuesta de feedback', ASSIGNMENT: 'Asignación', AUDIT: 'Auditoría' }

export default function HistoryPanel({ analysisId }: { analysisId: string }) {
  const [items, setItems] = useState<Event[]>([]); const [loading, setLoading] = useState(true); const [error, setError] = useState('')
  useEffect(() => { setLoading(true); void authRequest<{ items?: Event[] }>(`/analyses/${analysisId}/history`).then(data => setItems(data.items ?? [])).catch(() => setError('No se pudo consultar el historial del análisis.')).finally(() => setLoading(false)) }, [analysisId])
  return <section className="surface analysis-history" aria-labelledby="history-title"><h3 id="history-title">Historial de revisiones y modificaciones</h3>{loading && <p role="status">Consultando historial…</p>}{error && <p role="alert">{error}</p>}{!loading && !error && !items.length && <p role="status">No hay eventos históricos persistidos para este análisis.</p>}{!loading && !error && items.length > 0 && <ol>{items.map(item => <li key={`${item.event_type}-${item.reference_id}`}><p><strong>{labels[item.event_type] ?? item.event_type}</strong> · {item.action} · {item.source}</p><p>{item.actor_email ? `Responsable: ${item.actor_email}` : 'Responsable: sistema'}</p><time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString('es-PE')}</time>{item.event_type === 'FEEDBACK' && <p>{String(item.details?.comment ?? '')}</p>}{item.event_type === 'FEEDBACK_RESPONSE' && <p>{String(item.details?.response ?? '')}</p>}</li>)}</ol>}</section>
}
