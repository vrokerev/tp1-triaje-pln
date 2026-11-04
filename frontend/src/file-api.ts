import type { ContentRecord } from './content-api'

export async function downloadAttachment(record: ContentRecord) {
  const response = await fetch(`${import.meta.env.VITE_API_BASE_URL}/api/v1/contents/${encodeURIComponent(record.content_id)}/file`, { credentials: 'include', cache: 'no-store', signal: AbortSignal.timeout(30000) })
  if (!response.ok) throw new Error(response.status === 401 ? 'La sesión venció; vuelva a ingresar para recuperar el archivo.' : 'No se pudo recuperar el archivo o no tiene autorización. Intente nuevamente.')
  const file = await response.blob()
  if (file.size !== record.size_bytes) throw new Error('La descarga no se completó. Intente nuevamente.')
  const url = URL.createObjectURL(new Blob([file], { type: 'application/octet-stream' }))
  const anchor = document.createElement('a')
  anchor.href = url; anchor.download = record.original_filename || 'contenido'; document.body.append(anchor); anchor.click(); anchor.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
