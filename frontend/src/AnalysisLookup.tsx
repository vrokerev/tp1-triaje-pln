import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ApiError, authRequest } from './auth-api'
import AnalysisIdentity from './AnalysisIdentity'
import PriorityCard from './PriorityCard'
import PriorityScore from './PriorityScore'
import type { ScorePresentation } from './PriorityScore'
import type { PriorityPresentation } from './PriorityCard'
import type { IdentityValues } from './AnalysisIdentity'

interface Reference extends IdentityValues, Partial<PriorityPresentation>, Partial<ScorePresentation> { content_id: string; analysis_id: string; content_type: string }
export default function AnalysisLookup() {
  const [params, setParams] = useSearchParams()
  const initialCode = useRef(params.get('codigo') || '')
  const [code, setCode] = useState(initialCode.current)
  const [record, setRecord] = useState<Reference | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const active = useRef(false)
  useEffect(() => {
    const value = initialCode.current
    if (!/^AN-[0-9]{12}$/.test(value)) return
    const controller = new AbortController()
    active.current = true; setBusy(true)
    void authRequest<Reference>(`/analyses/by-code/${encodeURIComponent(value)}`, { signal: controller.signal })
      .then(data => { if (!controller.signal.aborted) setRecord(data) })
      .catch(() => { if (!controller.signal.aborted) setError('Análisis no disponible o no se pudo consultar. Vuelva a intentarlo.') })
      .finally(() => { if (!controller.signal.aborted) { active.current = false; setBusy(false) } })
    return () => { controller.abort(); active.current = false }
  }, [])
  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (active.current) return
    setRecord(null); setError('')
    const value = code.trim()
    if (!/^AN-[0-9]{12}$/.test(value)) { setError('Ingrese AN- seguido de 12 dígitos.'); return }
    active.current = true; setBusy(true)
    try { setRecord(await authRequest<Reference>(`/analyses/by-code/${encodeURIComponent(value)}`)); setParams({ codigo: value }, { replace: true }) }
    catch (failure) {
      setError(failure instanceof ApiError && failure.status === 404 ? 'Análisis no disponible.' : failure instanceof ApiError && failure.status === 401 ? 'La sesión venció. Vuelva a ingresar para consultar.' : failure instanceof ApiError && failure.status === 403 ? 'Esta consulta requiere el rol Verificador.' : 'No se pudo consultar el análisis. Conserve el código e intente nuevamente.')
    } finally { active.current = false; setBusy(false) }
  }
  return <section className="surface" aria-labelledby="lookup-title"><h2 id="lookup-title">Consultar análisis por código</h2><p>Recupera la identificación y fecha de un caso propio. El listado general de Bandeja sigue pendiente.</p>
    <form onSubmit={event => void submit(event)} noValidate className="text-registration-form" aria-busy={busy}>
      <label htmlFor="analysis-code-query">Código del análisis</label>
      <input id="analysis-code-query" value={code} onChange={event => { setCode(event.target.value); setRecord(null); setError('') }} required maxLength={15} disabled={busy} aria-describedby="lookup-help" />
      <p id="lookup-help" className="helper-text">Formato AN- y 12 dígitos. Disponible solo para el creador del contenido.</p>
      <button type="submit" disabled={busy}>{busy ? 'Consultando análisis…' : 'Consultar código'}</button>
    </form>
    {error && <p role="alert" className="admin-error">{error}</p>}
    {record && <table className="analysis-lookup-table"><caption>Resultado de consulta individual por código</caption><thead><tr><th scope="col">Análisis consultado</th></tr></thead><tbody><tr><td><div aria-label="Análisis recuperado"><AnalysisIdentity record={record} /><PriorityCard value={record} /><PriorityScore value={record} /><div className="record-actions"><Link className="text-link" to={`/contenidos/${record.content_id}`}>Abrir detalle del análisis</Link><Link className="text-link" to={`/resultado?analisis=${record.analysis_id}`}>{record.priority_available ? 'Ver resultado del análisis' : 'Ver estado del resultado'}</Link></div></div></td></tr></tbody></table>}
  </section>
}
