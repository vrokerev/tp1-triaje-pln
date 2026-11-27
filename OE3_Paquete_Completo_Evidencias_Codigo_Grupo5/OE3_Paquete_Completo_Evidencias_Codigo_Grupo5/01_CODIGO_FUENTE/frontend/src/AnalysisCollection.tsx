import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ApiError, authRequest } from './auth-api'
import AnalysisLookup from './AnalysisLookup'
import type { PriorityPresentation } from './PriorityCard'
import type { ScorePresentation } from './PriorityScore'

interface Row extends PriorityPresentation, ScorePresentation {
  analysis_id: string; content_id: string; analysis_code: string; analysis_created_at: string
  analysis_status: string; content_type: string; transport_status: string; normalization_status: string
}
interface Records { items: Row[]; total: number; page: number; page_size: number; priority_counts?: Record<'HIGH' | 'MEDIUM' | 'LOW', number> }
const types: Record<string, string> = { TEXT: 'Texto', URL: 'Enlace', FILE: 'Documento', IMAGE: 'Imagen' }

export default function AnalysisCollection({ history = false }: { history?: boolean }) {
  const [query, setQuery] = useSearchParams()
  const value = Number(query.get('pagina') || 1)
  const page = Number.isSafeInteger(value) && value >= 1 && value <= 100000 ? value : 1
  const [data, setData] = useState<Records | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refresh, setRefresh] = useState(0)
  const pageHeading = useRef<HTMLHeadingElement>(null)
  const focusAfterPage = useRef(false)
  const title = history ? 'Historial' : 'Bandeja de análisis'
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true); setError(''); setData(null)
    void authRequest<Records>(`/analyses/records?page=${page}&page_size=10`, { signal: controller.signal })
      .then(result => { if (!controller.signal.aborted) setData(result) })
      .catch(failure => {
        if (!controller.signal.aborted) setError(failure instanceof ApiError && failure.status === 401 ? 'La sesión venció. Vuelva a ingresar.' : failure instanceof ApiError && failure.status === 403 ? 'Esta consulta requiere el rol Verificador.' : 'No se pudieron consultar los registros. Intente nuevamente.')
      }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [page, refresh])
  useEffect(() => {
    if (data && focusAfterPage.current) {
      pageHeading.current?.focus()
      focusAfterPage.current = false
    }
  }, [data])
  useEffect(() => {
    if (!data?.items.some(row => row.transport_status === 'RUNNING')) return
    const controller = new AbortController()
    const timer = setTimeout(() => {
      void authRequest<Records>(`/analyses/records?page=${page}&page_size=10`, { signal: controller.signal })
        .then(result => { if (!controller.signal.aborted) setData(result) })
        .catch(() => { /* Keep the last confirmed data; manual refresh remains available. */ })
    }, 3000)
    return () => { clearTimeout(timer); controller.abort() }
  }, [data, page])
  function changePage(next: number) {
    focusAfterPage.current = true
    setQuery(previous => { const updated = new URLSearchParams(previous); updated.set('pagina', String(next)); return updated })
  }
  return <section aria-labelledby="collection-title">
    <div className="page-intro"><p className="access-caption">CONSULTA PRIVADA</p><h1 id="collection-title">{title}</h1>
      <p>{history ? 'Registro cronológico de tus análisis, del más reciente al más antiguo. Se muestran estados técnicos existentes; no representa revisiones ni decisiones editoriales.' : 'Análisis propios recuperados del servidor. La prioridad y el puntaje solo se muestran cuando el resultado está validado.'}</p></div>
    <section className="surface" aria-busy={loading}>
      <h2 ref={pageHeading} tabIndex={-1}>{history ? 'Análisis registrados' : 'Mis análisis'}</h2>
      <button className="secondary-button" disabled={loading} onClick={() => setRefresh(n => n + 1)}>Actualizar estados</button>
      {loading && <p role="status">Consultando registros…</p>}
      {error && <div role="alert"><p>{error}</p><button onClick={() => setRefresh(n => n + 1)}>Reintentar consulta</button></div>}
      {data && <>
        {data.priority_counts && <div className="priority-counts" aria-label="Contadores de prioridad">
          <div><strong>Alta</strong><span>{data.priority_counts.HIGH}</span></div>
          <div><strong>Media</strong><span>{data.priority_counts.MEDIUM}</span></div>
          <div><strong>Baja</strong><span>{data.priority_counts.LOW}</span></div>
        </div>}
        <p role="status">{data.total} registros propios · Página {page} de {Math.max(1, Math.ceil(data.total / data.page_size))}</p>
        {data.items.length > 0 && <p id="collection-scroll-help" className="helper-text">En pantallas estrechas, desplaza la tabla horizontalmente para consultar todas las columnas. Con teclado, enfoca la tabla y utiliza las flechas.</p>}
        {data.items.length === 0 ? <p>{data.total ? 'No hay registros en esta página.' : 'Aún no tiene análisis registrados.'}</p> :
          <div className="admin-table-scroll collection-scroll" tabIndex={0} role="region" aria-describedby="collection-scroll-help" aria-label={`Tabla de ${title}, desplazamiento horizontal`}>
            <table className="admin-table collection-table"><caption>{history ? 'Cronología de registros propios' : 'Registros propios de Bandeja'}</caption>
              <thead><tr>{['Código', 'Fecha de registro', 'Tipo', 'Estado del caso', 'Transporte PLN', 'Normalización', 'Prioridad', 'Puntaje', 'Acciones'].map(label => <th scope="col" key={label}>{label}</th>)}</tr></thead>
              <tbody>{data.items.map(row => <tr key={row.analysis_id}>
                <th scope="row">{row.analysis_code}</th>
                <td><time dateTime={row.analysis_created_at}>{new Intl.DateTimeFormat('es-PE', { timeZone: 'America/Lima', dateStyle: 'short', timeStyle: 'short' }).format(new Date(row.analysis_created_at))} (Perú)</time></td>
                <td>{types[row.content_type] || row.content_type}</td><td>{row.analysis_status}</td><td>{row.transport_status}</td><td>{row.normalization_status === 'NOT_STARTED' && row.transport_status === 'RUNNING' ? 'Esperando respuesta' : row.normalization_status === 'NOT_STARTED' && row.transport_status === 'FAILED' ? 'Sin respuesta para validar' : row.normalization_status}</td>
                <td>{row.priority_available ? row.priority_label : 'Sin prioridad validada'}</td>
                <td>{row.score_available ? `${row.priority_score} de 100` : 'Sin puntaje validado'}</td>
                <td><div className="record-actions"><Link to={`/contenidos/${row.content_id}`} aria-label={`Abrir detalle de ${row.analysis_code}`}>Abrir detalle</Link><Link to={`/resultado?analisis=${row.analysis_id}`} aria-label={`Consultar resultado de ${row.analysis_code}`}>Consultar resultado</Link></div></td>
              </tr>)}</tbody></table>
          </div>}
        <nav aria-label={`Paginación de ${title}`} className="record-actions">
          <button className="secondary-button" disabled={page <= 1} onClick={() => changePage(page - 1)}>Página anterior</button>
          <button className="secondary-button" disabled={page * data.page_size >= data.total} onClick={() => changePage(page + 1)}>Página siguiente</button>
        </nav>
      </>}
      {data?.items.some(row => row.priority_provider_mode === 'CONTROLLED_PROVIDER_TEST') && <p className="pending-banner"><strong>PROVEEDOR DE PRUEBA CONTROLADO · SIN INFERENCIA REAL DE FOUNDRY</strong></p>}
      <p className="helper-text">La recomendación orienta la revisión humana. El puntaje no es una probabilidad de falsedad.</p>
    </section>
    {!history && <AnalysisLookup />}
  </section>
}
