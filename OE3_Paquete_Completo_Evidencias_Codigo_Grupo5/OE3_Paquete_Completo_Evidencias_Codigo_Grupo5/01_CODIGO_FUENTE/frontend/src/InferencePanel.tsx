import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { claimQueuedAnalysis } from './analysis-workflow'

export interface InferenceState {
  application_status?: 'PENDING' | 'PROCESSING' | 'ANALYZED' | 'MANUAL_REVIEW_REQUIRED'
  requires_human_review?: true
  analysis_id: string; analysis_code: string; request_status: string; transport_status: string
  integration_ready: boolean; provider_mode: string; can_run: boolean; message: string
  model_name?: string | null; prompt_version?: string | null; error_code?: string | null
  result_available: boolean; unvalidated_output?: string; normalized?: boolean
  can_retry?: boolean
  metadata?: { response_model?: string; duration_ms?: number; network_phase?: string; usage?: Record<string, number> } | null
  normalization_status?: 'NOT_STARTED' | 'VALID' | 'INVALID' | 'ERROR'
  normalization_message?: string; normalization_error_code?: string | null
  normalized_result_available?: boolean; can_normalize?: boolean
}

async function request(path: string, init: RequestInit = {}): Promise<InferenceState> {
  const result = await fetch(`${import.meta.env.VITE_API_BASE_URL}/api/v1/analyses/${path}`, {
    ...init, credentials: 'include', cache: 'no-store', signal: init.signal ?? AbortSignal.timeout(10000),
    headers: { 'Content-Type': 'application/json' },
  })
  const data = await result.json().catch(() => ({})) as InferenceState & { detail?: string }
  // The API returns the same typed state on provider failures. Keep that state
  // available to the UI instead of discarding the case behind an HTTP error.
  if ([429, 502, 503, 504].includes(result.status) && data.analysis_id && data.transport_status && data.application_status === 'MANUAL_REVIEW_REQUIRED') return data
  if (!result.ok) throw new Error(result.status === 401 ? 'La sesión venció. Vuelva a ingresar.' : result.status === 403 ? 'Esta operación requiere el rol Verificador.' : result.status === 404 ? 'Análisis no disponible.' : data.message ?? data.detail ?? 'No se pudo completar la operación. Consulte el estado del caso.')
  if (!data.transport_status) throw new Error('No se recibió un estado técnico válido.')
  return data
}

export default function InferencePanel({ analysisId, onState, autoStart = false, onCompleted }: { analysisId: string; onState?: (status: string) => void; autoStart?: boolean; onCompleted?: () => void }) {
  const [state, setState] = useState<InferenceState | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [normalizing, setNormalizing] = useState(false)
  const [output, setOutput] = useState<string | null>(null)
  const active = useRef(false)
  const alive = useRef(true)
  const callback = useRef(onState); callback.current = onState
  const completed = useRef(onCompleted); completed.current = onCompleted
  const controller = useRef<AbortController | null>(null)
  const processing = busy || normalizing || state?.transport_status === 'RUNNING'
  async function refresh() {
    const next = await request(`${encodeURIComponent(analysisId)}/status`)
    if (alive.current) { setState(next); callback.current?.(next.request_status) }
    return next
  }
  useEffect(() => {
    alive.current = true; setState(null); setOutput(null); setError('')
    void refresh().catch(() => { if (alive.current) setError('No se pudo consultar el estado técnico. Vuelva a consultar.') })
    return () => { alive.current = false; controller.current?.abort() }
  // A case change remounts this panel in ContentDetail. Never invokes PLN on mount.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [analysisId])
  useEffect(() => {
    if (!busy && state?.transport_status !== 'RUNNING') return
    let stopped = false
    let timer: ReturnType<typeof setTimeout>
    let rounds = 0
    const poll = async () => {
      try { await refresh() } catch { /* Preserve last confirmed state; explicit refresh remains available. */ }
      if (!stopped && ++rounds < 70) timer = setTimeout(() => void poll(), 1000)
    }
    timer = setTimeout(() => void poll(), 600)
    return () => { stopped = true; clearTimeout(timer) }
  }, [busy, analysisId, state?.transport_status])

  async function run() {
    if (active.current || !state?.can_run) return
    active.current = true; setBusy(true); setError(''); setOutput(null)
    controller.current = new AbortController()
    const timer = setTimeout(() => controller.current?.abort(), 75000)
    try {
      const next = await request(`${encodeURIComponent(analysisId)}/run`, { method: 'POST', body: '{}', signal: controller.current.signal })
      if (alive.current) { setState(next); callback.current?.(next.request_status) }
    } catch (failure) {
      if (alive.current) {
        setError(failure instanceof Error && failure.name !== 'AbortError' ? failure.message : 'No se confirmó la respuesta. Consulte el estado; no se reenviará automáticamente.')
        try { await refresh() } catch { setState(value => value ? { ...value, can_run: false } : value) }
      }
    } finally { clearTimeout(timer); active.current = false; if (alive.current) setBusy(false) }
  }
  async function result() {
    setError('')
    try { const next = await request(`${encodeURIComponent(analysisId)}/technical-result`); if (alive.current) setOutput(next.unvalidated_output ?? null) }
    catch (failure) { if (alive.current) setError(failure instanceof Error ? failure.message : 'No se pudo consultar la respuesta técnica.') }
  }
  async function retry() {
    if (active.current || !state?.can_retry) return
    active.current = true; setBusy(true); setError('')
    controller.current = new AbortController()
    try {
      const next = await request(`${encodeURIComponent(analysisId)}/retry`, { method: 'POST', body: '{}', signal: controller.current.signal })
      if (alive.current) { setState(next); callback.current?.(next.request_status) }
    } catch (failure) {
      if (alive.current) {
        setError(failure instanceof Error ? failure.message : 'No se pudo iniciar el reintento. El caso se conserva.')
        try { await refresh() } catch { /* Preserve the confirmed case state. */ }
      }
    } finally { active.current = false; if (alive.current) setBusy(false) }
  }
  useEffect(() => {
    if (!autoStart || !state) return
    if (state.normalized_result_available) { completed.current?.(); return }
    if (state.can_run && !active.current && claimQueuedAnalysis(analysisId)) void run()
  // Only an explicit handoff from successful registration can initiate a POST.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoStart, state, analysisId])
  async function normalize() {
    if (active.current || !state?.can_normalize) return
    active.current = true; setNormalizing(true); setError('')
    try {
      const next = await request(`${encodeURIComponent(analysisId)}/normalize`, { method: 'POST', body: '{}' })
      if (alive.current) { setState(next); callback.current?.(next.request_status) }
    } catch (failure) {
      if (alive.current) {
        setError(failure instanceof Error ? failure.message : 'No se pudo validar la respuesta almacenada.')
        try { await refresh() } catch { /* Explicit state refresh remains available. */ }
      }
    } finally { active.current = false; if (alive.current) setNormalizing(false) }
  }
  return <section className="inference-panel" aria-labelledby="inference-title" aria-busy={processing}>
    <h3 id="inference-title">Integración de PLN · Estado técnico</h3>
    {processing && <p className="processing-indicator" data-testid="processing-indicator" role="status" aria-live="polite"><span className="processing-spinner" aria-hidden="true" />{normalizing ? 'Validando la respuesta almacenada…' : 'Procesando el análisis…'}</p>}
    {state?.provider_mode === 'CONTROLLED_PROVIDER_TEST' && <p className="pending-banner" role="note"><strong>PROVEEDOR DE PRUEBA CONTROLADO · SIN INFERENCIA REAL DE FOUNDRY</strong></p>}
    {!state && !error && <p role="status">Consultando integración con el backend…</p>}
    {state && <><p data-testid="inference-state">Estado técnico: <strong>{state.transport_status}</strong></p><p role="status">{state.message}</p>
      {state.application_status === 'MANUAL_REVIEW_REQUIRED' && <p role="alert">El análisis automático no está disponible. Este caso requiere revisión manual; no se asignó una prioridad ni un puntaje automáticos.</p>}
      {state.error_code === 'PROVIDER_TIMEOUT' && state.metadata?.network_phase && <p className="helper-text">Diagnóstico de espera: {({
        CONNECTING: 'No se confirmó la conexión con el proveedor.',
        TLS_HANDSHAKE: 'La conexión se abrió, pero no se completó la conexión segura.',
        SENDING_REQUEST: 'No se confirmó el envío completo de la solicitud.',
        WAITING_RESPONSE_HEADERS: 'Se completó el envío, pero no llegó una respuesta HTTP dentro del límite.',
        READING_RESPONSE_BODY: 'El proveedor empezó a responder, pero la respuesta no se completó dentro del límite.',
      } as Record<string, string>)[state.metadata.network_phase] ?? 'No hay confirmación de respuesta completa.'}</p>}
      <p className="helper-text">Todos los casos requieren revisión humana, incluso si la prioridad recomendada es baja.</p>
      {!state.integration_ready && <p className="pending-banner">Integración externa no configurada o sin autorización de consumo. Esta pantalla no envía contenido a un modelo mientras falte configuración válida.</p>}
      {state.can_run && <p>Esta acción enviará el texto almacenado y su contexto declarado al servicio de PLN. Puede generar consumo facturable si se utiliza Foundry. El resultado necesitará validación y revisión humana.</p>}
      <div className="record-actions"><button type="button" disabled={!state.can_run || busy} onClick={() => void run()}>{busy ? 'Solicitud en curso…' : 'Solicitar procesamiento'}</button>
        {state.can_retry && <button type="button" disabled={busy} onClick={() => void retry()}>Reintentar procesamiento</button>}
        <button type="button" disabled={normalizing} onClick={() => void refresh().then(() => setError('')).catch(() => setError('No se pudo consultar el estado técnico.'))}>Consultar estado técnico</button>
        {state.result_available && <button type="button" onClick={() => void result()}>Ver respuesta técnica sin validar</button>}</div>
      {state.model_name && <p>Modelo configurado: {state.model_name}. Plantilla: {state.prompt_version}. {state.normalization_status === 'VALID' ? 'Contrato estructural validado; requiere revisión humana.' : 'No hay un contrato estructural validado disponible.'}</p>}
      {state.transport_status === 'RESPONSE_RECEIVED' && state.normalization_status && <section aria-label="Normalización de respuesta"><h4>Validación estructural · HU-13</h4>
        <p data-testid="normalization-state">Estado de normalización: <strong>{state.normalization_status}</strong></p>
        <p role={state.normalization_status === 'INVALID' || state.normalization_status === 'ERROR' ? 'alert' : 'status'}>{state.normalization_message}</p>
        {state.can_normalize && <button type="button" disabled={normalizing || busy} onClick={() => void normalize()}>{normalizing ? 'Validando respuesta…' : 'Validar respuesta almacenada'}</button>}
        {state.normalized_result_available && <Link className="text-link" to={`/resultado?analisis=${encodeURIComponent(analysisId)}`}>Ver resultado del análisis</Link>}
        <p className="helper-text">Esta validación utiliza la respuesta almacenada; no realiza otra inferencia. Un contrato válido no acredita veracidad factual.</p>
      </section>}
    </>}
    {busy && <p role="status">Solicitud iniciada desde el navegador. Se muestra el estado que confirma el backend; no se estima un porcentaje de avance.</p>}
    {error && <p role="alert" className="admin-error">{error}</p>}
    {!state && error && <button type="button" onClick={() => void refresh().then(() => setError('')).catch(() => setError('No se pudo consultar el estado técnico. Vuelva a consultar.'))}>Consultar estado técnico</button>}
    {output !== null && <section aria-label="Respuesta técnica no normalizada"><h4>Salida no validada · Respuesta técnica original</h4><pre className="unvalidated-output">{output}</pre></section>}
    <p className="helper-text">La prioridad y el puntaje se consultan en Resultado cuando existe una normalización válida. El seguimiento avanzado corresponde a una historia posterior. Una respuesta de transporte no acredita exactitud factual. No se repiten llamadas al abrir o recargar el caso.</p>
  </section>
}
