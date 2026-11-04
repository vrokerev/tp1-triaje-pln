import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { contentRequest } from './content-api'
import type { ContentRecord } from './content-api'

export default function ContentDetail({ contentId, processing = false }: { contentId: string; processing?: boolean }) {
  const [record, setRecord] = useState<ContentRecord | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true); setRecord(null); setError('')
    void contentRequest<ContentRecord>(`/contents/${encodeURIComponent(contentId)}`, { signal: controller.signal }).then(result => {
      if (!controller.signal.aborted) setRecord(result)
    }).catch(failure => { if (!controller.signal.aborted) setError(failure instanceof Error ? failure.message : 'No se pudo consultar el contenido.') })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [contentId, attempt])
  return <section className="future-view" aria-labelledby="record-title"><div className="page-intro"><p className="access-caption">CONSULTA PRIVADA</p><h1 id="record-title">{processing ? 'Procesamiento' : 'Contenido registrado'}</h1><p>Consulta del registro desde PostgreSQL, disponible únicamente para su creador.</p></div>
    {loading && <p role="status">Consultando el contenido con el servidor…</p>}
    {error && <div className="surface"><p role="alert" className="admin-error">{error}</p><button onClick={() => setAttempt(value => value + 1)}>Volver a consultar</button></div>}
    {record && <section className="surface"><h2>{processing ? (record.analysis_status === 'PENDING' ? 'Caso registrado, PLN pendiente' : 'Estado del caso registrado') : 'Registro recuperado'}</h2>
      <p className="admin-success">{record.analysis_status === 'PENDING' ? 'Contenido registrado correctamente. Análisis de PLN pendiente.' : 'Contenido recuperado. Se muestra el texto y su estado almacenado.'}</p>
      <dl className="record-metadata"><div><dt>Identificador interno del contenido</dt><dd>{record.content_id}</dd></div><div><dt>Identificador interno del caso</dt><dd>{record.analysis_id}</dd></div><div><dt>Estado almacenado del caso</dt><dd>{record.analysis_status}</dd></div><div><dt>Registro técnico</dt><dd>{new Intl.DateTimeFormat('es-PE', { dateStyle: 'medium', timeStyle: 'medium', timeZone: 'America/Lima' }).format(new Date(record.created_at))} (hora de Perú)</dd></div></dl>
      {processing && <p className="pending-banner">Funcionalidad pendiente de implementación: ejecución y seguimiento del análisis de PLN. Esta pantalla no envía contenido a un modelo ni calcula prioridad o score.</p>}
      {record.source_url && <dl className="record-metadata"><div><dt>URL original</dt><dd data-testid="source-url">{record.source_url}</dd></div><div><dt>Procedencia del texto</dt><dd>{record.text_origin === 'AUTOMATIC' ? 'Recuperado automáticamente' : 'Proporcionado manualmente'}</dd></div><div><dt>Extracción almacenada</dt><dd>{record.extraction_status === 'READY' ? 'Texto recuperado' : 'No se afirma extracción automática'}</dd></div></dl>}
      <h3>Texto original registrado</h3><pre className="registered-text" data-testid="registered-text">{record.raw_text}</pre>
      <div className="record-actions">{processing ? <Link className="text-link" to={`/contenidos/${record.content_id}`}>Abrir contenido registrado</Link> : <Link className="text-link" to={`/procesamiento?contenido=${record.content_id}`}>Continuar al procesamiento</Link>}<Link className="text-link" to="/nuevo-analisis">Registrar otro contenido</Link></div>
    </section>}
  </section>
}
