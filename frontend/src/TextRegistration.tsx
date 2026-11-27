import { useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { queueAnalysis } from './analysis-workflow'
import { contentRequest, MAX_TEXT_CHARACTERS } from './content-api'
import type { ContentRecord } from './content-api'
import UrlRegistration from './UrlRegistration'
import FileRegistration from './FileRegistration'
import ContentContextFields, { contextPayload, contextError, emptyContext } from './ContentContextFields'
import AnalysisIdentity from './AnalysisIdentity'

export default function TextRegistration() {
  const navigate = useNavigate()
  const [mode, setMode] = useState<'text' | 'url' | 'file'>('text')
  const [fileOpened, setFileOpened] = useState(false)
  function chooseMode(value: 'text' | 'url' | 'file') { setMode(value); if (value === 'file') setFileOpened(true) }
  const [text, setText] = useState('')
  const [context, setContext] = useState(emptyContext)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState<ContentRecord | null>(null)
  const inFlight = useRef(false)
  const request = useRef<{ fingerprint: string; key: string } | null>(null)
  const count = Array.from(text).length

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (inFlight.current || saved) return
    setError('')
    if (!text.trim()) { setError('El texto es obligatorio y no puede contener solo espacios.'); return }
    if (count > MAX_TEXT_CHARACTERS) { setError('El texto supera el máximo de 100 000 caracteres.'); return }
    if (text.includes('\0')) { setError('El texto no puede contener caracteres nulos.'); return }
    if (contextError(context)) { setError(contextError(context)); return }
    const metadata = contextPayload(context)
    const fingerprint = JSON.stringify([text, metadata])
    if (!request.current || request.current.fingerprint !== fingerprint) request.current = { fingerprint, key: crypto.randomUUID() }
    inFlight.current = true
    setBusy(true)
    try {
      const result = await contentRequest<ContentRecord>('/contents/text', { method: 'POST', body: JSON.stringify({ raw_text: text, idempotency_key: request.current.key, ...metadata }) })
      setSaved(result)
      queueAnalysis(result.analysis_id)
      navigate(`/procesamiento?contenido=${encodeURIComponent(result.content_id)}`, { state: { automaticAnalysis: result.analysis_id } })
    } catch (failure) { setError(failure instanceof Error ? failure.message : 'No se pudo confirmar el registro. El texto se conserva.') }
    finally { inFlight.current = false; setBusy(false) }
  }

  return <section className="future-view" aria-labelledby="new-text-title">
    <div className="page-intro"><p className="access-caption">REGISTRO DE CONTENIDO</p><h1 id="new-text-title">Nuevo análisis</h1><p>Al registrar un texto, se guardará el caso y se iniciará su análisis automático. Verás el procesamiento y después el resultado. Todos los casos requieren revisión humana.</p><p className="helper-text">El análisis envía el texto a Foundry y puede generar consumo en Azure. No se reintenta automáticamente si el proveedor falla.</p></div>
    <section className="surface">
      <div role="tablist" aria-label="Tipo de contenido" className="content-tabs" onKeyDown={event => { if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) { event.preventDefault(); const modes = ['text', 'url', 'file'] as const; const next = event.key === 'Home' ? 'text' : event.key === 'End' ? 'file' : modes[(modes.indexOf(mode) + (event.key === 'ArrowRight' ? 1 : 2)) % 3]; chooseMode(next); document.getElementById(`${next}-tab`)?.focus() } }}><button type="button" role="tab" aria-selected={mode === 'text'} tabIndex={mode === 'text' ? 0 : -1} aria-controls="text-panel" id="text-tab" onClick={() => setMode('text')}>Texto</button>
        <button type="button" role="tab" aria-selected={mode === 'url'} tabIndex={mode === 'url' ? 0 : -1} aria-controls="url-panel" id="url-tab" onClick={() => setMode('url')}>Enlace</button>
        <button type="button" role="tab" aria-selected={mode === 'file'} tabIndex={mode === 'file' ? 0 : -1} aria-controls="file-panel" id="file-tab" onClick={() => chooseMode('file')}>Archivo / imagen</button></div>
      <p id="future-formats" className="helper-text">Texto, Enlace y Archivo / imagen disponibles con contexto opcional.</p>
      <div hidden={mode !== 'text'} id="text-panel" role="tabpanel" aria-labelledby="text-tab"><form onSubmit={event => void submit(event)} noValidate className="text-registration-form" aria-busy={busy}>
        <label htmlFor="raw-text">Contenido textual <span aria-hidden="true">*</span></label>
        <p id="raw-text-help" className="helper-text">Obligatorio. Hasta 100 000 caracteres. Se conservan el texto enviado, las tildes y los saltos de línea.</p>
        <textarea id="raw-text" name="raw_text" rows={10} value={text} disabled={busy} required aria-invalid={!!error} aria-describedby={`raw-text-help raw-text-count${error ? ' raw-text-error' : ''}`}
          onChange={event => { setText(event.target.value); setSaved(null); setError('') }} placeholder="Escribe o pega aquí el contenido que deseas registrar" />
        <p id="raw-text-count" className="helper-text">{count.toLocaleString('es-PE')} / 100 000 caracteres</p>
        <ContentContextFields prefix="text" value={context} onChange={setContext} disabled={busy || !!saved} />
        {error && <p id="raw-text-error" role="alert" className="admin-error">{error}</p>}
        <button type="submit" disabled={busy || !!saved}>{busy ? 'Registrando contenido…' : 'Registrar contenido'}</button>
        {busy && <p role="status">Confirmando el registro con el servidor…</p>}
      </form></div>
      <div hidden={mode !== 'url'} id="url-panel" role="tabpanel" aria-labelledby="url-tab"><UrlRegistration /></div>
      {fileOpened && <div hidden={mode !== 'file'} id="file-panel" role="tabpanel" aria-labelledby="file-tab"><FileRegistration /></div>}
    </section>
    {saved && mode === 'text' && <section className="surface registration-success" aria-label="Confirmación de registro">
      <p role="status">Contenido registrado correctamente. Análisis de PLN pendiente.</p>
      <p>Abriendo el procesamiento del caso. Allí se iniciará la solicitud y se mostrará el estado confirmado por el servidor.</p>
      <AnalysisIdentity record={saved} />
      <dl className="record-metadata"><div><dt>Identificador interno del contenido</dt><dd>{saved.content_id}</dd></div><div><dt>Identificador interno del caso</dt><dd>{saved.analysis_id}</dd></div></dl>
      <div className="record-actions"><Link className="text-link" to={`/contenidos/${saved.content_id}`}>Abrir contenido registrado</Link><Link className="text-link" to={`/procesamiento?contenido=${saved.content_id}`}>Continuar al procesamiento</Link>
        <button type="button" className="secondary-button" onClick={() => { setSaved(null); setText(''); setContext(emptyContext()); setError(''); request.current = null; document.getElementById('raw-text')?.focus() }}>Registrar otro contenido</button></div>
      <p className="helper-text">El resultado aparecerá cuando Foundry responda y se valide su estructura. La recomendación requiere revisión humana.</p>
    </section>}
  </section>
}
