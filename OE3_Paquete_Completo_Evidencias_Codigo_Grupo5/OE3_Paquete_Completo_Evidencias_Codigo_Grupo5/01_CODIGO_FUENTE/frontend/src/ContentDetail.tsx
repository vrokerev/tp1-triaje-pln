import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { contentRequest } from './content-api'
import type { ContentRecord } from './content-api'
import { downloadAttachment } from './file-api'
import { CONTEXT_FIELDS } from './ContentContextFields'
import AnalysisIdentity from './AnalysisIdentity'
import InferencePanel from './InferencePanel'
import PriorityCard from './PriorityCard'
import PriorityScore from './PriorityScore'
import HumanReviewPanel from './HumanReviewPanel'
import FeedbackPanel from './FeedbackPanel'
import HistoryPanel from './HistoryPanel'

export default function ContentDetail({ contentId, processing = false }: { contentId: string; processing?: boolean }) {
  const location = useLocation()
  const navigate = useNavigate()
  const [record, setRecord] = useState<ContentRecord | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [attempt, setAttempt] = useState(0)
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true); setRecord(null); setError('')
    void contentRequest<ContentRecord>(`/contents/${encodeURIComponent(contentId)}`, { signal: controller.signal }).then(result => {
      if (!controller.signal.aborted) setRecord(result)
    }).catch(failure => { if (!controller.signal.aborted) setError(failure instanceof Error ? failure.message : 'No se pudo consultar el contenido.') })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [contentId, attempt, processing])
  return <section className="future-view" aria-labelledby="record-title"><div className="page-intro"><p className="access-caption">CONSULTA PRIVADA</p><h1 id="record-title">{processing ? 'Procesamiento' : 'Contenido registrado'}</h1><p>Consulta del registro desde PostgreSQL, disponible únicamente para su creador.</p></div>
    {loading && <p role="status">Consultando el contenido con el servidor…</p>}
    {error && <div className="surface"><p role="alert" className="admin-error">{error}</p><button onClick={() => setAttempt(value => value + 1)}>Volver a consultar</button></div>}
    {record && <section className="surface"><h2>{processing ? (record.analysis_status === 'PENDING' ? 'Caso registrado, PLN pendiente' : 'Estado del caso registrado') : 'Registro recuperado'}</h2>
      <p className="admin-success">{record.analysis_status === 'PENDING' ? 'Contenido registrado correctamente. Análisis de PLN pendiente.' : 'Contenido recuperado. Se muestra el texto y su estado almacenado.'}</p>
      <AnalysisIdentity record={record} showStatus={false} />
      {!processing && <><PriorityCard value={record} /><PriorityScore value={record} /><Link className="text-link" to={`/resultado?analisis=${record.analysis_id}`}>{record.priority_available ? "Ver resultado del análisis" : "Ver estado del resultado"}</Link></>}
      {!processing && <HumanReviewPanel analysisId={record.analysis_id} automaticExplanation={record.explanation} />}
      {!processing && <FeedbackPanel analysisId={record.analysis_id} />}
      {!processing && <HistoryPanel analysisId={record.analysis_id} />}
      <dl className="record-metadata"><div><dt>Tipo de contenido</dt><dd>{({ TEXT: 'Texto', URL: 'Enlace', FILE: 'Documento', IMAGE: 'Imagen' } as Record<string, string>)[record.content_type ?? ''] ?? 'No disponible'}</dd></div></dl>
      <dl className="record-metadata"><div><dt>Identificador interno del contenido</dt><dd>{record.content_id}</dd></div><div><dt>Identificador interno del caso</dt><dd>{record.analysis_id}</dd></div><div><dt>Estado almacenado del caso</dt><dd>{record.analysis_status}</dd></div><div><dt>Fecha y hora de registro del contenido</dt><dd>{new Intl.DateTimeFormat('es-PE', { dateStyle: 'medium', timeStyle: 'medium', timeZone: 'America/Lima' }).format(new Date(record.created_at))} (hora de Perú)</dd></div></dl>
      <section aria-labelledby="context-detail-title"><h3 id="context-detail-title">Información de contexto</h3><dl className="record-metadata context-metadata">{CONTEXT_FIELDS.map(field => <div key={field.key}><dt>{field.label}</dt><dd data-testid={`stored-${field.key}`}>{record[field.key] ?? 'No especificado'}</dd></div>)}</dl></section>
      {processing && <InferencePanel key={record.analysis_id} analysisId={record.analysis_id}
        autoStart={location.state?.automaticAnalysis === record.analysis_id}
        onCompleted={() => navigate(`/resultado?analisis=${encodeURIComponent(record.analysis_id)}`, { replace: true })}
        onState={status => setRecord(value => value ? { ...value, analysis_status: status } : value)} />}
      {record.source_url && <dl className="record-metadata"><div><dt>URL original</dt><dd data-testid="source-url">{record.source_url}</dd></div><div><dt>Procedencia del texto</dt><dd>{record.text_origin === 'AUTOMATIC' ? 'Recuperado automáticamente' : 'Proporcionado manualmente'}</dd></div><div><dt>Extracción almacenada</dt><dd>{record.extraction_status === 'READY' ? 'Texto recuperado' : 'No se afirma extracción automática'}</dd></div></dl>}
      {record.original_filename && <><h3>Adjunto privado</h3><dl className="record-metadata"><div><dt>Nombre original</dt><dd>{record.original_filename}</dd></div><div><dt>Formato validado</dt><dd>{record.mime_type}</dd></div><div><dt>Tamaño</dt><dd>{record.size_bytes?.toLocaleString('es-PE')} bytes</dd></div><div><dt>Estado de extracción</dt><dd>{record.extraction_status}</dd></div></dl><p>{record.extraction_message}</p><button type="button" disabled={downloading} onClick={() => { if (downloading) return; setDownloading(true); setDownloadError(''); void downloadAttachment(record).catch(failure => setDownloadError(failure instanceof Error ? failure.message : 'No se pudo descargar el archivo.')).finally(() => setDownloading(false)) }}>{downloading ? 'Recuperando archivo…' : 'Descargar archivo original'}</button><p className="helper-text">Archivo original privado; no se certifica libre de malware. Revise el texto y los posibles errores de OCR.</p>{downloadError && <p role="alert">{downloadError}</p>}</>}
      <h3>{record.original_filename ? 'Texto extraído' : 'Texto original registrado'}</h3>{record.original_filename && !record.extracted_text ? <p className="pending-banner">No hay texto utilizable preparado. Se conserva el adjunto; no se ejecutó PLN ni se inventó una interpretación.</p> : <pre className="registered-text" data-testid="registered-text">{record.original_filename ? record.extracted_text : record.raw_text}</pre>}
      <div className="record-actions">{processing ? <Link className="text-link" to={`/contenidos/${record.content_id}`}>Abrir contenido registrado</Link> : <Link className="text-link" to={`/procesamiento?contenido=${record.content_id}`}>Continuar al procesamiento</Link>}<Link className="text-link" to="/nuevo-analisis">Registrar otro contenido</Link></div>
    </section>}
  </section>
}
