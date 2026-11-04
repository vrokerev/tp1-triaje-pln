export const CONTEXT_FIELDS = [
  { key: 'context_origin', label: 'Origen', limit: 1000, rows: 2 },
  { key: 'context_author', label: 'Autor', limit: 300, rows: 1 },
  { key: 'context_channel', label: 'Canal', limit: 300, rows: 1 },
  { key: 'context_reason', label: 'Motivo de revisión', limit: 2000, rows: 4 },
] as const
export type ContextKey = typeof CONTEXT_FIELDS[number]['key']
export type ContentContext = Record<ContextKey, string>
export type ContextPayload = Record<ContextKey, string | null>
export const emptyContext = (): ContentContext => ({ context_origin: '', context_author: '', context_channel: '', context_reason: '' })

export function contextPayload(value: ContentContext): ContextPayload {
  // Same whitespace set as Python str.strip; preserve every significant value verbatim.
  const hasText = /[^\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]/u
  return Object.fromEntries(CONTEXT_FIELDS.map(field => [field.key, hasText.test(value[field.key]) ? value[field.key] : null])) as ContextPayload
}
export function contextFieldError(key: ContextKey, value: string): string {
  const field = CONTEXT_FIELDS.find(field => field.key === key)!
  if (Array.from(value).length > field.limit) return `${field.label} admite hasta ${field.limit} caracteres.`
  if (value.includes('\0') || /\p{Surrogate}/u.test(value)) return `${field.label} requiere Unicode válido y no admite caracteres nulos.`
  return ''
}
export function contextError(context: ContentContext) { return CONTEXT_FIELDS.map(field => contextFieldError(field.key, context[field.key])).find(Boolean) || '' }

export default function ContentContextFields({ prefix, value, onChange, disabled = false }: { prefix: string; value: ContentContext; onChange: (value: ContentContext) => void; disabled?: boolean }) {
  return <fieldset className="content-context" disabled={disabled} aria-describedby={`${prefix}-context-help`}>
    <legend>Contexto del contenido</legend>
    <p id={`${prefix}-context-help`} className="helper-text">Todos los campos son opcionales. Registra solo lo que conoces; los campos vacíos quedarán sin especificar.</p>
    <div className="form-grid">{CONTEXT_FIELDS.map(field => {
      const id = `${prefix}-${field.key}`
      const error = contextFieldError(field.key, value[field.key])
      return <div className={`context-field ${field.key === 'context_reason' ? 'context-reason' : ''}`} key={field.key}>
        <label htmlFor={id}>{field.label} <span className="helper-text">(opcional)</span></label>
        <textarea id={id} name={field.key} value={value[field.key]} rows={field.rows} aria-invalid={!!error} aria-describedby={`${id}-help${error ? ` ${id}-error` : ''}`} onChange={event => onChange({ ...value, [field.key]: event.target.value })} />
        <p id={`${id}-help`} className="helper-text">{Array.from(value[field.key]).length} / {field.limit} caracteres</p>
        {error && <p id={`${id}-error`} className="admin-error">{error}</p>}
      </div>
    })}</div>
  </fieldset>
}
