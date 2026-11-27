import { ApiError, authRequest } from './auth-api'
import type { ScorePresentation } from './PriorityScore'
import type { PriorityPresentation } from './PriorityCard'
import type { ContextPayload } from './ContentContextFields'

export interface ContentRecord extends Partial<ContextPayload>, Partial<PriorityPresentation>, Partial<ScorePresentation> {
  content_id: string; analysis_id: string; created_by: string; raw_text: string;
  created_at: string; analysis_status: string
  analysis_code?: string; analysis_created_at?: string
  explanation?: string | null
  source_url?: string | null; text_origin?: 'MANUAL' | 'AUTOMATIC' | null; extraction_status?: string
  content_type?: 'TEXT' | 'URL' | 'FILE' | 'IMAGE'; extracted_text?: string | null; extraction_message?: string | null;
  original_filename?: string | null; mime_type?: string | null; size_bytes?: number | null; file_sha256?: string | null
}
export const MAX_TEXT_CHARACTERS = 100_000

export async function contentRequest<T>(path: string, init?: RequestInit): Promise<T> {
  try { return await authRequest<T>(path, init) }
  catch (error) {
    if (error instanceof ApiError) {
      const messages: Record<number, string> = {
        401: 'La sesión venció. Conserve su texto antes de volver a ingresar.',
        403: 'Esta operación está disponible exclusivamente para el Verificador.',
        404: 'Contenido no disponible o sin autorización para consultarlo.',
        413: 'La solicitud supera el tamaño permitido. El texto se conserva.',
        422: path.includes('/url') ? 'Revise la URL y el texto. Si utilizó extracción automática, recupérela nuevamente o aporte texto manual.' : 'Revise el texto: es obligatorio, admite hasta 100 000 caracteres y no puede contener caracteres nulos.',
        503: 'No se pudo confirmar la operación. El texto se conserva; reintente la misma solicitud.',
      }
      throw new ApiError(error.status, messages[error.status] ?? error.message)
    }
    throw new Error('No se pudo confirmar la respuesta del servidor. El texto se conserva; reintente sin cambiarlo para evitar duplicados.')
  }
}
