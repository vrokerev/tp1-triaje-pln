import { useEffect, useState } from 'react'
import { authRequest } from './auth-api'
import { useAuth } from './auth'

type Reply = { id: string; author_id: string; created_at: string; response: string }
type Feedback = { id: string; author_id: string; created_at: string; comment: string; responses: Reply[] }

export default function FeedbackPanel({ analysisId }: { analysisId: string }) {
  const { user } = useAuth()
  const [items, setItems] = useState<Feedback[]>([]); const [comment, setComment] = useState(''); const [reply, setReply] = useState<Record<string, string>>({}); const [error, setError] = useState(''); const [loading, setLoading] = useState(true); const [busy, setBusy] = useState(false)
  const load = () => { setLoading(true); return authRequest<{ items?: Feedback[] }>(`/analyses/${analysisId}/feedback`).then(data => setItems(data.items ?? [])).catch(() => setError('No se pudo consultar el feedback.')).finally(() => setLoading(false)) }
  useEffect(() => { void load() }, [analysisId])
  const submitComment = () => { if (!comment.trim()) { setError('Escriba un comentario.'); return }; setBusy(true); setError(''); void authRequest(`/analyses/${analysisId}/feedback`, { method: 'POST', body: JSON.stringify({ comment }) }).then(() => { setComment(''); void load() }).catch(() => setError('No se pudo guardar el comentario.')).finally(() => setBusy(false)) }
  const submitReply = (feedbackId: string) => { const value = reply[feedbackId] ?? ''; if (!value.trim()) { setError('Escriba una respuesta.'); return }; setBusy(true); setError(''); void authRequest(`/feedback/${feedbackId}/responses`, { method: 'POST', body: JSON.stringify({ response: value }) }).then(() => { setReply(current => ({ ...current, [feedbackId]: '' })); void load() }).catch(() => setError('No se pudo guardar la respuesta.')).finally(() => setBusy(false)) }
  return <section className="surface feedback-panel" aria-labelledby="feedback-title"><h3 id="feedback-title">Feedback del análisis</h3>{loading && <p role="status">Consultando comentarios…</p>}{!loading && !items.length && <p role="status">No hay comentarios registrados.</p>}{!loading && items.map(item => <article className="feedback-item" key={item.id}><p><strong>Comentario</strong> · {new Date(item.created_at).toLocaleString('es-PE')}</p><p>{item.comment}</p>{item.responses.map(response => <div className="feedback-response" key={response.id}><p><strong>Respuesta del Supervisor/Editor</strong> · {new Date(response.created_at).toLocaleString('es-PE')}</p><p>{response.response}</p></div>)}{(user?.role === 'SUPERVISOR' || user?.role === 'ADMIN') && <><textarea aria-label={`Responder al comentario ${item.id}`} value={reply[item.id] ?? ''} onChange={event => setReply(current => ({ ...current, [item.id]: event.target.value }))} /><button type="button" disabled={busy} onClick={() => submitReply(item.id)}>Responder</button></>}</article>)}<label>Nuevo comentario<textarea value={comment} onChange={event => setComment(event.target.value)} /></label><button type="button" disabled={busy} onClick={submitComment}>Agregar comentario</button>{error && <p role="alert">{error}</p>}</section>
}
