import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, authRequest } from './auth-api'
import AnalysisIdentity from './AnalysisIdentity'
import type { IdentityValues } from './AnalysisIdentity'

interface Reference extends IdentityValues { content_id: string; analysis_id: string; content_type: string }
export default function AnalysisLookup() {
  const [code, setCode] = useState('')
  const [record, setRecord] = useState<Reference | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const active = useRef(false)
  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (active.current) return
    setRecord(null); setError('')
    const value = code.trim()
    if (!/^AN-[0-9]{12}$/.test(value)) { setError('Ingrese AN- seguido de 12 dígitos.'); return }
    active.current = true; setBusy(true)
    try { setRecord(await authRequest<Reference>(`/analyses/by-code/${encodeURIComponent(value)}`)) }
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
    {record && <div aria-label="Análisis recuperado"><AnalysisIdentity record={record} /><Link className="text-link" to={`/contenidos/${record.content_id}`}>Abrir detalle del análisis</Link></div>}
  </section>
}
