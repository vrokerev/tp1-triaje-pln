import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, authRequest } from './auth-api'
import AnalysisIdentity from './AnalysisIdentity'

export interface NormalizedDocument {
  analysis_id: string; content_id: string; analysis_code: string; analysis_created_at: string
  normalization_status: 'VALID'; request_status: string; schema_version: string; normalized_at: string; source_sha256: string
  provider_mode: string; priority_level: 'LOW' | 'MEDIUM' | 'HIGH'; priority_label: 'Baja' | 'Media' | 'Alta'
  priority_score: number; indicators: { indicator_type: string; severity: string; evidence_text: string }[]
  explanation: string; model_name: string; prompt_version: string
}

export default function NormalizedResult({ analysisId }: { analysisId: string }) {
  const [document, setDocument] = useState<NormalizedDocument | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setDocument(null); setError('')
    void authRequest<NormalizedDocument>(`/analyses/${encodeURIComponent(analysisId)}/normalized-result`, { signal: controller.signal })
      .then(data => { if (!controller.signal.aborted) setDocument(data) })
      .catch(failure => {
        if (!controller.signal.aborted) setError(failure instanceof ApiError && failure.status === 404 ? 'Análisis no disponible.' : failure instanceof ApiError && failure.status === 401 ? 'Inicie sesión para consultar el resultado.' : failure instanceof ApiError && failure.status === 403 ? 'Esta consulta requiere el rol Verificador.' : failure instanceof ApiError && failure.status === 409 ? 'No hay un resultado estructurado válido para este caso.' : 'No se pudo consultar el resultado estructurado. Vuelva a consultar.')
      })
    return () => controller.abort()
  }, [analysisId, attempt])
  return <section className="future-view"><div className="page-intro"><p className="access-caption">CONSULTA TÉCNICA PRIVADA · HU-13</p><h1>Resultado estructurado</h1><p>Validación de estructura y persistencia. La presentación funcional de prioridad y score corresponde a HU-14/HU-15.</p></div>
    {!document && !error && <p role="status">Consultando el resultado estructurado con el servidor…</p>}
    {error && <section className="surface"><p role="alert" className="admin-error">{error}</p><button onClick={() => setAttempt(value => value + 1)}>Volver a consultar</button></section>}
    {document && <section className="surface">
      {document.provider_mode === 'CONTROLLED_PROVIDER_TEST' && <p className="pending-banner"><strong>PROVEEDOR DE PRUEBA CONTROLADO · SIN INFERENCIA REAL DE FOUNDRY</strong></p>}
      <AnalysisIdentity record={{ ...document, analysis_status: document.request_status }} />
      <h2>Campos normalizados · Vista técnica HU-13</h2>
      <p className="admin-success">Contrato estructural válido y persistido en PostgreSQL.</p>
      <p>Recomendación automática pendiente de revisión humana. La puntuación indica priorización; no es porcentaje de falsedad ni certeza factual. Un JSON válido no demuestra que el contenido ni el razonamiento sean correctos.</p>
      <pre className="unvalidated-output normalized-document" data-testid="normalized-document">{JSON.stringify({
        priority_level: document.priority_level, priority_label: document.priority_label, priority_score: document.priority_score,
        indicators: document.indicators, explanation: document.explanation, model_name: document.model_name,
        prompt_version: document.prompt_version, schema_version: document.schema_version,
        normalized_at: document.normalized_at, source_sha256: document.source_sha256,
      }, null, 2)}</pre>
      <div className="record-actions"><Link to={`/procesamiento?contenido=${document.content_id}`}>Volver al procesamiento</Link><Link to={`/contenidos/${document.content_id}`}>Abrir contenido registrado</Link></div>
    </section>}
  </section>
}
