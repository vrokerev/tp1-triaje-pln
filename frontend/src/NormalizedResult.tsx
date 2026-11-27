import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, authRequest } from './auth-api'
import AnalysisIdentity from './AnalysisIdentity'
import PriorityCard from './PriorityCard'
import PriorityScore from './PriorityScore'
import type { ScorePresentation } from './PriorityScore'
import type { PriorityPresentation } from './PriorityCard'
export interface NormalizedDocument extends PriorityPresentation, ScorePresentation {
  analysis_id: string; content_id: string; analysis_code: string; analysis_created_at: string
  normalization_status: 'VALID'; request_status: string; schema_version: string; normalized_at: string; source_sha256: string
  provider_mode: string; priority_level: 'LOW' | 'MEDIUM' | 'HIGH'; priority_label: 'Baja' | 'Media' | 'Alta'
  priority_score: number; indicators: { indicator_type: string; severity: string; evidence_text: string }[]
  explanation: string | null; model_name: string; prompt_version: string
}

const severityLabel: Record<string, string> = { LOW: 'Baja', MEDIUM: 'Media', HIGH: 'Alta' }

function AnalysisIndicators({ indicators }: { indicators: NormalizedDocument['indicators'] }) {
  return <section className="analysis-explanation" aria-labelledby="indicators-heading">
    <h2 id="indicators-heading">Indicadores y evidencia</h2>
    {indicators.length === 0
      ? <p role="status">El servicio no proporcionó indicadores para este análisis.</p>
      : <div className="indicator-list">{indicators.map((indicator, index) => <article className="indicator-card" key={`${indicator.indicator_type}-${index}`}>
        <h3>Tipo recibido: {indicator.indicator_type}</h3>
        <p><strong>Severidad:</strong> {severityLabel[indicator.severity] ?? 'No especificada'} ({indicator.severity})</p>
        <p><strong>Texto asociado recibido:</strong> {indicator.evidence_text}</p>
        <p className="helper-text">El servicio entregó este texto como evidencia asociada. La interfaz no interpreta el significado ni afirma que el contenido sea falso.</p>
      </article>)}</div>}
  </section>
}

function AnalysisExplanation({ explanation }: { explanation: string | null }) {
  return <section className="analysis-explanation" aria-labelledby="explanation-heading">
    <h2 id="explanation-heading">Explicación del análisis</h2>
    {explanation?.trim() ? <p>{explanation}</p> : <p role="status">El backend no proporcionó una explicación interpretativa para este análisis.</p>}
    <p className="helper-text">Esta explicación es una ayuda para el triaje y requiere revisión humana. No constituye un veredicto sobre la veracidad del contenido.</p>
  </section>
}

export default function NormalizedResult({ analysisId }: { analysisId: string }) {
  const [document, setDocument] = useState<NormalizedDocument | null>(null)
  const [pending, setPending] = useState<(PriorityPresentation & ScorePresentation & { analysis_code: string; analysis_created_at: string; request_status: string; content_id: string; normalization_status: string }) | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setDocument(null); setPending(null); setError('')
    void authRequest<NormalizedDocument>(`/analyses/${encodeURIComponent(analysisId)}/normalized-result`, { signal: controller.signal })
      .then(data => { if (!controller.signal.aborted) setDocument(data) })
      .catch(async failure => {
        if (failure instanceof ApiError && failure.status === 409 && !controller.signal.aborted) {
          try {
            const state = await authRequest<NonNullable<typeof pending>>(`/analyses/${encodeURIComponent(analysisId)}/status`, { signal: controller.signal })
            if (!controller.signal.aborted) setPending(state)
            return
          } catch { /* Keep the original safe unavailable message if state cannot be read. */ }
        }
        if (!controller.signal.aborted) setError(failure instanceof ApiError && failure.status === 404 ? 'Análisis no disponible.' : failure instanceof ApiError && failure.status === 401 ? 'Inicie sesión para consultar el resultado.' : failure instanceof ApiError && failure.status === 403 ? 'Esta consulta requiere el rol Verificador.' : failure instanceof ApiError && failure.status === 409 ? 'No hay un resultado estructurado válido para este caso.' : 'No se pudo consultar el resultado estructurado. Vuelva a consultar.')
      })
    return () => controller.abort()
  }, [analysisId, attempt])
  return <section className="future-view"><div className="page-intro"><p className="access-caption">CONSULTA PRIVADA</p><h1>Resultado del análisis</h1><p>Recomendación para orientar la atención de revisión periodística humana.</p></div>
    {!document && !pending && !error && <p role="status">Consultando el resultado estructurado con el servidor…</p>}
    {error && <section className="surface"><p role="alert" className="admin-error">{error}</p><button onClick={() => setAttempt(value => value + 1)}>Volver a consultar</button></section>}
    {pending && <section className="surface"><AnalysisIdentity record={{ ...pending, analysis_status: pending.request_status }} /><PriorityCard value={pending} /><PriorityScore value={pending} /><p>Estado de normalización: {pending.normalization_status}</p><div className="record-actions"><Link className="text-link" to={`/procesamiento?contenido=${pending.content_id}`}>Volver al procesamiento</Link><Link className="text-link" to={`/contenidos/${pending.content_id}`}>Abrir contenido registrado</Link></div><button onClick={() => setAttempt(value => value + 1)}>Volver a consultar</button></section>}
    {document && <section className="surface">
      <AnalysisIdentity record={{ ...document, analysis_status: document.request_status }} />
      <PriorityCard value={document} /><PriorityScore value={document} />
      <AnalysisExplanation explanation={document.explanation} />
      <AnalysisIndicators indicators={document.indicators} />
      <details className="technical-inspection"><summary>Inspeccionar campos técnicos de HU-13</summary>
      <h2>Campos normalizados · Vista técnica HU-13</h2>
      <p className="admin-success">Contrato estructural válido y persistido en PostgreSQL.</p>
      <p>Recomendación automática pendiente de revisión humana. La puntuación indica priorización; no es porcentaje de falsedad ni certeza factual. Un JSON válido no demuestra que el contenido ni el razonamiento sean correctos.</p>
      <pre className="unvalidated-output normalized-document" data-testid="normalized-document">{JSON.stringify({
        priority_level: document.priority_level, priority_label: document.priority_label, priority_score: document.priority_score,
        indicators: document.indicators, explanation: document.explanation, model_name: document.model_name,
        prompt_version: document.prompt_version, schema_version: document.schema_version,
        normalized_at: document.normalized_at, source_sha256: document.source_sha256,
      }, null, 2)}</pre></details>
      <div className="record-actions"><Link className="text-link" to={`/procesamiento?contenido=${document.content_id}`}>Volver al procesamiento</Link><Link className="text-link" to={`/contenidos/${document.content_id}`}>Abrir contenido registrado</Link></div>
    </section>}
  </section>
}
