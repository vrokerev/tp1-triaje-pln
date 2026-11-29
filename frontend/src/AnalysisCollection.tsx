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
  const q = query.get('q') || ''
  const priorityFilter = query.get('prioridad') || ''
  const statusFilter = query.get('estado') || ''
  const sortBy = query.get('orden') || 'created_at'
  const sortDir = query.get('dir') === 'asc' ? 'asc' : 'desc'
  const [searchInput, setSearchInput] = useState(q)
  const [data, setData] = useState<Records | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refresh, setRefresh] = useState(0)
  const pageHeading = useRef<HTMLHeadingElement>(null)
  const focusAfterPage = useRef(false)
  const title = history ? 'Historial' : 'Bandeja de análisis'
  const hasFilters = Boolean(q || priorityFilter || statusFilter || sortBy !== 'created_at' || sortDir !== 'desc')

  function buildApiPath() {
    const params = new URLSearchParams({ page: String(page), page_size: '10', sort_by: sortBy, sort_dir: sortDir })
    if (q.trim()) params.set('q', q.trim())
    if (priorityFilter) params.set('priority', priorityFilter)
    if (statusFilter) params.set('status', statusFilter)
    return `/analyses/records?${params.toString()}`
  }

  useEffect(() => {
    const controller = new AbortController()
    setLoading(true); setError(''); setData(null)
    void authRequest<Records>(buildApiPath(), { signal: controller.signal })
      .then(result => { if (!controller.signal.aborted) setData(result) })
      .catch(failure => {
        if (!controller.signal.aborted) setError(failure instanceof ApiError && failure.status === 401 ? 'La sesión venció. Vuelva a ingresar.' : failure instanceof ApiError && failure.status === 403 ? 'Esta consulta requiere el rol Verificador.' : 'No se pudieron consultar los registros. Intente nuevamente.')
      }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [page, q, priorityFilter, statusFilter, sortBy, sortDir, refresh])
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
      void authRequest<Records>(buildApiPath(), { signal: controller.signal })
        .then(result => { if (!controller.signal.aborted) setData(result) })
        .catch(() => { /* Keep the last confirmed data; manual refresh remains available. */ })
    }, 3000)
    return () => { clearTimeout(timer); controller.abort() }
  }, [data, page, q, priorityFilter, statusFilter, sortBy, sortDir])
  function changePage(next: number) {
    focusAfterPage.current = true
    setQuery(previous => { const updated = new URLSearchParams(previous); updated.set('pagina', String(next)); return updated })
  }
  function updateFilter(key: string, val: string) {
    setQuery(previous => {
      const updated = new URLSearchParams(previous)
      if (val) updated.set(key, val)
      else updated.delete(key)
      updated.set('pagina', '1')
      return updated
    })
  }
  function resetFilters() {
    setSearchInput('')
    setQuery(new URLSearchParams({ pagina: '1' }))
  }
  function toggleSort(column: string) {
    setQuery(previous => {
      const updated = new URLSearchParams(previous)
      const currentCol = updated.get('orden') || 'created_at'
      const currentDir = updated.get('dir') === 'asc' ? 'asc' : 'desc'
      const nextDir = currentCol === column && currentDir === 'desc' ? 'asc' : 'desc'
      updated.set('orden', column)
      updated.set('dir', nextDir)
      updated.set('pagina', '1')
      return updated
    })
  }
  const sortColumns: Record<string, string> = {
    'Código': 'code',
    'Fecha de registro': 'created_at',
    'Estado del caso': 'status',
    'Prioridad': 'priority',
    'Puntaje': 'score',
  }
  return <section aria-labelledby="collection-title">
    <div className="page-intro"><p className="access-caption">CONSULTA PRIVADA</p><h1 id="collection-title">{title}</h1>
      <p>{history ? 'Registro cronológico de tus análisis, del más reciente al más antiguo. Se muestran estados técnicos existentes; no representa revisiones ni decisiones editoriales.' : 'Análisis propios recuperados del servidor. La prioridad y el puntaje solo se muestran cuando el resultado está validado.'}</p></div>
    <section className="surface" aria-busy={loading}>
      <h2 ref={pageHeading} tabIndex={-1}>{history ? 'Análisis registrados' : 'Mis análisis'}</h2>
      <form className="record-actions" role="search" aria-label="Buscar y filtrar análisis" onSubmit={e => { e.preventDefault(); updateFilter('q', searchInput.trim()) }}>
        <label>Buscar <input type="search" placeholder="Código AN- o texto" value={searchInput} onChange={e => setSearchInput(e.target.value)} /></label>
        <button type="submit" className="secondary-button">Buscar</button>
        <label>Prioridad <select value={priorityFilter} onChange={e => updateFilter('prioridad', e.target.value)}>
          <option value="">Todas</option><option value="HIGH">Alta</option><option value="MEDIUM">Media</option><option value="LOW">Baja</option><option value="NONE">Sin prioridad validada</option>
        </select></label>
        <label>Estado <select value={statusFilter} onChange={e => updateFilter('estado', e.target.value)}>
          <option value="">Todos</option><option value="PERSISTED">PERSISTED</option><option value="PENDING">PENDING</option><option value="FAILED">FAILED</option><option value="RECEIVED">RECEIVED</option>
        </select></label>
        <label>Ordenar por <select value={sortBy} onChange={e => updateFilter('orden', e.target.value)}>
          <option value="created_at">Fecha</option><option value="code">Código</option><option value="priority">Prioridad</option><option value="score">Puntaje</option><option value="status">Estado</option>
        </select></label>
        <button type="button" className="secondary-button" onClick={() => updateFilter('dir', sortDir === 'asc' ? 'desc' : 'asc')}>
          {sortDir === 'asc' ? 'Orden: Ascendente ↑' : 'Orden: Descendente ↓'}
        </button>
        {hasFilters && <button type="button" className="secondary-button" onClick={resetFilters}>Restablecer filtros</button>}
        <button type="button" className="secondary-button" disabled={loading} onClick={() => setRefresh(n => n + 1)}>Actualizar estados</button>
      </form>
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
        {data.items.length === 0 ? <p>{hasFilters ? 'No se encontraron análisis que coincidan con los filtros aplicados.' : data.total ? 'No hay registros en esta página.' : 'Aún no tiene análisis registrados.'}</p> :
          <div className="admin-table-scroll collection-scroll" tabIndex={0} role="region" aria-describedby="collection-scroll-help" aria-label={`Tabla de ${title}, desplazamiento horizontal`}>
            <table className="admin-table collection-table"><caption>{history ? 'Cronología de registros propios' : 'Registros propios de Bandeja'}</caption>
              <thead><tr>{['Código', 'Fecha de registro', 'Tipo', 'Estado del caso', 'Transporte PLN', 'Normalización', 'Prioridad', 'Puntaje', 'Acciones'].map(label => {
                const colKey = sortColumns[label]
                const active = colKey && sortBy === colKey
                return <th scope="col" key={label}>
                  {colKey ? (
                    <button type="button" className="secondary-button" onClick={() => toggleSort(colKey)}>
                      {label}{active ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                    </button>
                  ) : label}
                </th>
              })}</tr></thead>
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
