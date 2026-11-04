import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, authRequest } from './auth-api'
import type { ContentRecord } from './content-api'
import ContentContextFields, { contextPayload, contextError, emptyContext } from './ContentContextFields'
import AnalysisIdentity from './AnalysisIdentity'

interface Options { max_bytes: number; extensions: string[] }
export default function FileRegistration() {
  const [options, setOptions] = useState<Options | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [context, setContext] = useState(emptyContext)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [saved, setSaved] = useState<ContentRecord | null>(null)
  const [attempt, setAttempt] = useState(0)
  const active = useRef(false)
  const request = useRef<{ file: File; context: string; key: string } | null>(null)
  const input = useRef<HTMLInputElement>(null)
  useEffect(() => {
    const controller = new AbortController()
    void authRequest<Options>('/contents/file-options', { signal: controller.signal }).then(value => { if (!controller.signal.aborted) { setOptions(value); setError('') } }).catch(() => { if (!controller.signal.aborted) setError('No se pudieron consultar los límites. Reintente antes de adjuntar.') })
    return () => controller.abort()
  }, [attempt])
  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (active.current || saved || !options) return
    setError('')
    if (!file) { setError('Seleccione un archivo.'); return }
    if (!file.size) { setError('El archivo está vacío.'); return }
    if (!options.extensions.some(extension => file.name.toLowerCase().endsWith(extension))) { setError('Tipos permitidos: PDF, DOCX, JPG/JPEG y PNG.'); return }
    if (file.size > options.max_bytes) { setError('El archivo supera el tamaño máximo configurado.'); return }
    if (contextError(context)) { setError(contextError(context)); return }
    const metadata = contextPayload(context)
    const fingerprint = JSON.stringify(metadata)
    if (!request.current || request.current.file !== file || request.current.context !== fingerprint) request.current = { file, context: fingerprint, key: crypto.randomUUID() }
    const form = new FormData(); form.append('file', file); form.append('idempotency_key', request.current.key)
    form.append('context_json', JSON.stringify(metadata))
    active.current = true; setBusy(true)
    try {
      const result = await authRequest<ContentRecord>('/contents/file', { method: 'POST', body: form, signal: AbortSignal.timeout(60000) })
      setSaved(result)
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.message : 'No se pudo confirmar el adjunto. La selección se conserva; reintente sin cambiarla. Si el navegador la perdió, vuelva a seleccionar el mismo archivo.')
    } finally { active.current = false; setBusy(false) }
  }
  return <div className="text-registration-form">
    <p>Adjunte un documento o imagen. Se almacenará de forma privada y se creará un caso pendiente de PLN.</p>
    {!options && <><p role="status">Consultando formatos y límite del servidor…</p><button type="button" onClick={() => setAttempt(value => value + 1)}>Reintentar consulta de límites</button></>}
    {options && <p id="file-help" className="helper-text">PDF, DOCX, JPG/JPEG y PNG. Máximo {(options.max_bytes / 1048576).toLocaleString('es-PE')} MiB. Los archivos se validan en el servidor; no se certifican libres de malware. No adjunte datos sensibles en una demostración.</p>}
    <form onSubmit={event => void submit(event)} className="text-registration-form" noValidate aria-busy={busy}>
      <label htmlFor="source-file">Archivo o imagen <span aria-hidden="true">*</span></label>
      <input ref={input} id="source-file" type="file" accept=".pdf,.docx,.jpg,.jpeg,.png" required disabled={busy || !!saved || !options} aria-describedby="file-help" onChange={event => { setFile(event.target.files?.[0] ?? null); setError(''); request.current = null }} />
      {file && <dl className="record-metadata"><div><dt>Archivo seleccionado</dt><dd>{file.name}</dd></div><div><dt>Tamaño</dt><dd>{file.size.toLocaleString('es-PE')} bytes</dd></div></dl>}
      <ContentContextFields prefix="file" value={context} onChange={setContext} disabled={busy || !!saved} />
      {error && <p role="alert" className="admin-error">{error}</p>}
      <button type="submit" disabled={busy || !!saved || !options}>{busy ? 'Validando y registrando adjunto…' : 'Adjuntar y registrar caso'}</button>
      {busy && <p role="status">Carga y extracción en curso. Espere la confirmación; no se ejecuta PLN.</p>}
    </form>
    {saved && <section aria-label="Confirmación de adjunto" className="registration-success"><p role="status">Archivo registrado correctamente. Caso PENDING; análisis de PLN pendiente.</p><AnalysisIdentity record={saved} /><h2>Resultado de extracción</h2><p>{saved.extraction_status === 'READY' ? 'Texto recuperado' : saved.extraction_status === 'NO_TEXT' ? 'Sin texto utilizable' : 'Extracción fallida'}. {saved.extraction_message}</p>
      {saved.extracted_text && <><h3>Vista previa del texto extraído</h3><pre className="registered-text" data-testid="file-extracted-text">{saved.extracted_text}</pre><p className="helper-text">Revise el texto; el OCR puede cometer errores.</p></>}
      {!saved.extracted_text && <p className="pending-banner">El archivo está conservado; no existe texto preparado para analizar. No se inventaron contenido ni resultados.</p>}
      <dl className="record-metadata"><div><dt>Identificador interno del contenido</dt><dd>{saved.content_id}</dd></div><div><dt>Identificador interno del caso</dt><dd>{saved.analysis_id}</dd></div></dl>
      <div className="record-actions"><Link to={`/contenidos/${saved.content_id}`}>Abrir adjunto registrado</Link><button type="button" className="secondary-button" onClick={() => { setSaved(null); setContext(emptyContext()); setFile(null); setError(''); request.current = null; if (input.current) input.current.value = '' }}>Registrar otro adjunto</button></div>
    </section>}
  </div>
}
