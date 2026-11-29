import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { contentRequest, MAX_TEXT_CHARACTERS } from './content-api'
import type { ContentRecord } from './content-api'
import ContentContextFields, { contextPayload, contextError, emptyContext } from './ContentContextFields'
import AnalysisIdentity from './AnalysisIdentity'

interface Extraction { status: 'READY' | 'NO_TEXT' | 'FAILED'; message: string; text: string | null; extraction_receipt: string | null }
export function validWebUrl(value: string) {
  try {
    if (!value || value.length > 4096 || /[\s\\\x00-\x1f\x7f]/.test(value) || /%(?![\da-f]{2})/i.test(value)) return false
    const parsed = new URL(value)
    return /^https?:\/\//i.test(value) && ['http:', 'https:'].includes(parsed.protocol) && !!parsed.hostname && !parsed.username && !parsed.password && !value.split('/')[2]?.includes('@')
  } catch { return false }
}

export default function UrlRegistration() {
  const [url, setUrl] = useState('')
  const [text, setText] = useState('')
  const [context, setContext] = useState(emptyContext)
  const [origin, setOrigin] = useState<'MANUAL' | 'AUTOMATIC'>('MANUAL')
  const [preview, setPreview] = useState<Extraction | null>(null)
  const [recovering, setRecovering] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [saved, setSaved] = useState<ContentRecord | null>(null)
  const active = useRef<AbortController | null>(null)
  const version = useRef(0)
  const savingRef = useRef(false)
  const pending = useRef<{ fingerprint: string; key: string } | null>(null)
  useEffect(() => () => active.current?.abort(), [])

  function changeUrl(value: string) {
    version.current++; active.current?.abort(); active.current = null; setRecovering(false)
    if (preview || origin === 'AUTOMATIC') setNotice('La URL cambió. La extracción anterior ya no corresponde; recupere nuevamente o aporte texto manual.')
    if (origin === 'AUTOMATIC') setText('')
    setOrigin('MANUAL'); setPreview(null); setUrl(value); setError('')
  }
  async function recover() {
    if (active.current || savingRef.current || saved) return
    setError(''); setNotice('')
    if (!validWebUrl(url)) { setError('Ingrese una URL HTTP o HTTPS válida y sin credenciales.'); return }
    const current = version.current
    const controller = new AbortController(); active.current = controller; setRecovering(true)
    try {
      const result = await contentRequest<Extraction>('/contents/url/extract', { method: 'POST', body: JSON.stringify({ source_url: url }), signal: controller.signal })
      if (!controller.signal.aborted && current === version.current) {
        setPreview(result)
        if (result.status === 'READY' && result.text) {
          setText(prev => {
            if (!prev.trim()) {
              setOrigin('AUTOMATIC')
              return result.text!
            }
            return prev
          })
        }
      }
    } catch (failure) {
      if (!controller.signal.aborted && current === version.current) setError(failure instanceof Error ? failure.message : 'No se pudo recuperar el enlace. Puede aportar texto manual.')
    } finally { if (current === version.current) { active.current = null; setRecovering(false) } }
  }
  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (savingRef.current || saved || recovering) return
    setError('')
    if (!validWebUrl(url)) { setError('Ingrese una URL HTTP o HTTPS válida y sin credenciales.'); return }
    if (!text.trim() || text.includes('\0') || Array.from(text).length > MAX_TEXT_CHARACTERS) { setError('El texto asociado es obligatorio, sin caracteres nulos y de hasta 100 000 caracteres.'); return }
    if (contextError(context)) { setError(contextError(context)); return }
    const metadata = contextPayload(context)
    const fingerprint = JSON.stringify([url, text, origin, metadata])
    if (pending.current?.fingerprint !== fingerprint) pending.current = { fingerprint, key: crypto.randomUUID() }
    savingRef.current = true; setSaving(true)
    try {
      const result = await contentRequest<ContentRecord>('/contents/url', { method: 'POST', body: JSON.stringify({ source_url: url, raw_text: text, text_origin: origin, extraction_receipt: origin === 'AUTOMATIC' ? preview?.extraction_receipt : null, idempotency_key: pending.current!.key, ...metadata }) })
      setSaved(result)
    } catch (failure) { setError(failure instanceof Error ? failure.message : 'No se pudo registrar. Se conservan URL y texto.') }
    finally { savingRef.current = false; setSaving(false) }
  }
  return <div className="text-registration-form">
    <p className="helper-text">Registra la URL original con texto recuperado o aportado manualmente. No se ejecuta PLN.</p>
    <form onSubmit={event => void submit(event)} noValidate className="text-registration-form" aria-busy={saving}>
      <label htmlFor="source-url">URL de la fuente <span aria-hidden="true">*</span></label>
      <input type="url" id="source-url" value={url} required maxLength={4096} disabled={saving || !!saved} onChange={event => changeUrl(event.target.value)} aria-describedby="url-help" />
      <p id="url-help" className="helper-text">HTTP o HTTPS, hasta 4096 caracteres y sin credenciales. La recuperación solo consulta destinos públicos y puertos web estándar.</p>
      <button type="button" onClick={() => void recover()} disabled={recovering || saving || !!saved}>{recovering ? 'Recuperando texto…' : 'Recuperar texto del enlace'}</button>
      {recovering && <p role="status">Extracción pendiente. Puede seguir escribiendo texto manual.</p>}
      {notice && <p role="status" className="pending-banner">{notice}</p>}
      {preview && <section aria-label="Resultado de recuperación"><p role="status">{preview.status === 'READY' ? 'Extracción disponible' : preview.status === 'NO_TEXT' ? 'Sin texto recuperable' : 'Extracción fallida'}: {preview.message}</p>
        {preview.status === 'READY' && <><h2>Vista previa del texto recuperado</h2><pre className="registered-text" data-testid="extraction-preview">{preview.text}</pre><button type="button" className="secondary-button" disabled={saving || !!saved} onClick={() => { setText(preview.text!); setOrigin('AUTOMATIC'); setNotice('Se utilizará el texto recuperado automáticamente. Cualquier edición lo convertirá en texto manual.') }}>Usar texto recuperado</button></>}
      </section>}
      <label htmlFor="url-text">Texto asociado <span aria-hidden="true">*</span></label>
      <p id="url-text-help" className="helper-text">Obligatorio para crear el caso. Puede pegar texto manual si la página falla o requiere JavaScript.</p>
      <textarea id="url-text" rows={10} required value={text} disabled={saving || !!saved} aria-describedby="url-text-help url-text-count" onChange={event => { setText(event.target.value); setOrigin('MANUAL'); setError('') }} />
      <p id="url-text-count" className="helper-text">{Array.from(text).length.toLocaleString('es-PE')} / 100 000 caracteres · {origin === 'AUTOMATIC' ? 'Recuperado automáticamente' : 'Proporcionado manualmente'}</p>
      <ContentContextFields prefix="url" value={context} onChange={setContext} disabled={saving || !!saved} />
      {error && <p role="alert" className="admin-error">{error}</p>}
      <button type="submit" disabled={saving || recovering || !!saved}>{saving ? 'Registrando enlace…' : 'Registrar enlace'}</button>
    </form>
    {saved && <section className="registration-success" aria-label="Confirmación de enlace"><p role="status">Enlace registrado correctamente. Caso PENDING; análisis de PLN pendiente.</p><AnalysisIdentity record={saved} /><p>Procedencia: {saved.text_origin === 'AUTOMATIC' ? 'recuperado automáticamente' : 'texto manual; no se afirma extracción automática'}.</p><dl className="record-metadata"><div><dt>Identificador interno del contenido</dt><dd>{saved.content_id}</dd></div><div><dt>Identificador interno del caso</dt><dd>{saved.analysis_id}</dd></div></dl><div className="record-actions"><Link to={`/contenidos/${saved.content_id}`}>Abrir enlace registrado</Link><button type="button" className="secondary-button" onClick={() => { setSaved(null); setContext(emptyContext()); setUrl(''); setText(''); setPreview(null); setOrigin('MANUAL'); setNotice(''); setError(''); pending.current = null }}>Registrar otro enlace</button></div></section>}
  </div>
}
