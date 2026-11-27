// Unit HTTP doubles only. Real FastAPI/PostgreSQL and external HTTP are covered separately.
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import InferencePanel from '../src/InferencePanel'
import NormalizedResult from '../src/NormalizedResult'
const state = { analysis_id: 'case13', analysis_code: 'AN-000000000013', request_status: 'REQUESTED', transport_status: 'RESPONSE_RECEIVED', integration_ready: false, provider_mode: 'CONTROLLED_PROVIDER_TEST', can_run: false, result_available: true, message: 'Respuesta técnica recibida.', normalization_status: 'NOT_STARTED', normalization_message: 'Pendiente de validación', can_normalize: true }
const valid = { ...state, request_status: 'PERSISTED', normalization_status: 'VALID', normalization_message: 'Resultado estructurado válido y persistido.', normalized_result_available: true, can_normalize: false }
const doc = { priority_available: true, priority_provider_mode: 'CONTROLLED_PROVIDER_TEST', priority_message: 'Prioridad recomendada para revisión humana. No representa una verificación de veracidad.', analysis_id: 'case13', content_id: 'content13', analysis_code: state.analysis_code, analysis_created_at: '2026-11-04T12:00:00Z', normalization_status: 'VALID', request_status: 'PERSISTED', provider_mode: 'CONTROLLED_PROVIDER_TEST', priority_level: 'HIGH', priority_label: 'Alta', priority_score: 83, indicators: [], explanation: '<script>window.bad=true</script> Texto no confiable.', model_name: 'Phi-4-mini-instruct', prompt_version: 'tp1-triage-v1', schema_version: 'tp1-triage-normalization-v1' }
const docWithIndicator = { ...doc, indicators: [{ indicator_type: 'FUENTE_NO_VERIFICADA', severity: 'MEDIUM', evidence_text: 'anuncia un corte de agua sin fuente oficial' }], explanation: 'La afirmación requiere atención por ausencia de fuente. Requiere revisión humana.' }
const response = (body: unknown, status = 200) => ({ ok: status < 400, status, json: async () => body })
it('HU-13: normalizar una respuesta almacenada envía solo {} y no invoca /run', async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(response(state)).mockResolvedValue(response(valid)); vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><InferencePanel analysisId="case13" /></MemoryRouter>)
  const button = await screen.findByRole('button', { name: 'Validar respuesta almacenada' })
  fireEvent.click(button); fireEvent.click(button)
  expect(await screen.findByTestId('normalization-state')).toHaveTextContent('VALID')
  await screen.findByRole('link', { name: 'Ver resultado del análisis' })
  const posts = fetcher.mock.calls.filter(([, init]) => init.method === 'POST')
  expect(posts).toHaveLength(1); expect(posts[0][0]).toContain('/case13/normalize')
  expect(JSON.parse(posts[0][1].body)).toEqual({})
  expect(fetcher.mock.calls.some(([url]) => url.endsWith('/run'))).toBe(false)
})
it.each(['INVALID','ERROR'])('HU-13: estado %s no muestra un resultado válido ni fabrica score', async status => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({ ...state, normalization_status: status, normalization_message: 'Contrato rechazado; caso conservado.', can_normalize: status === 'ERROR' })))
  render(<MemoryRouter><InferencePanel analysisId="case13" /></MemoryRouter>)
  expect(await screen.findByRole('alert')).toHaveTextContent('Contrato rechazado')
  expect(screen.queryByRole('link', { name: 'Ver resultado del análisis' })).not.toBeInTheDocument()
})
it('HU-13: consulta estructurada conserva etiquetas, identidad y HTML como texto literal', async () => {
  const fetcher = vi.fn().mockResolvedValue(response(doc)); vi.stubGlobal('fetch', fetcher)
  const { container } = render(<MemoryRouter><NormalizedResult analysisId="case13" /></MemoryRouter>)
  fireEvent.click(await screen.findByText('Inspeccionar campos técnicos de HU-13'))
  expect(await screen.findByTestId('normalized-document')).toHaveTextContent('"priority_label": "Alta"')
  expect(screen.getByTestId('analysis-code')).toHaveTextContent(state.analysis_code)
  expect(screen.getByTestId('normalized-document')).toHaveTextContent('"priority_score": 83')
  expect(screen.getByText(/SIN INFERENCIA REAL/)).toBeInTheDocument()
  expect(screen.getByText(/no es porcentaje de falsedad/)).toBeInTheDocument()
  expect(container.querySelector('script')).toBeNull()
  expect(fetcher).toHaveBeenCalledTimes(1)
  expect(fetcher.mock.calls[0][1]).toMatchObject({ cache: 'no-store', credentials: 'include' })
  expect(fetcher.mock.calls[0][0]).toContain('/normalized-result')
})
it('HU-16: Resultado muestra explicación, tipo, severidad y evidencia recibidos del backend', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response(docWithIndicator)))
  render(<MemoryRouter><NormalizedResult analysisId="case13" /></MemoryRouter>)
  expect(await screen.findByRole('heading', { name: 'Explicación del análisis' })).toBeInTheDocument()
  expect(screen.getByText(docWithIndicator.explanation)).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'Tipo recibido: FUENTE_NO_VERIFICADA' })).toBeInTheDocument()
  expect(screen.getByRole('article')).toHaveTextContent('Severidad: Media (MEDIUM)')
  expect(screen.getByText(docWithIndicator.indicators[0].evidence_text)).toBeInTheDocument()
  expect(screen.getByText(/ayuda para el triaje y requiere revisión humana/)).toBeInTheDocument()
})
it('HU-16: Resultado indica cuando el backend entrega cero indicadores', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response(doc)))
  render(<MemoryRouter><NormalizedResult analysisId="case13" /></MemoryRouter>)
  expect(await screen.findByText('El servicio no proporcionó indicadores para este análisis.')).toBeInTheDocument()
  expect(screen.getByText(doc.explanation)).toBeInTheDocument()
})
it.each([[401,'Inicie sesión'],[403,'Verificador'],[404,'Análisis no disponible'],[409,'No hay un resultado'],[503,'No se pudo consultar']])('HU-13: consulta %i no representa campos inválidos como resultado', async (code, message) => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({ detail: 'No hay resultado' }, code as number)))
  render(<MemoryRouter><NormalizedResult analysisId="case13" /></MemoryRouter>)
  expect(await screen.findByRole('alert')).toHaveTextContent(message as string)
  expect(screen.queryByTestId('normalized-document')).not.toBeInTheDocument()
})
it('HU-13: error de red permite consultar nuevamente sin normalizar ni inferir', async () => {
  const fetcher = vi.fn().mockRejectedValueOnce(new TypeError('network')).mockResolvedValue(response(doc)); vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><NormalizedResult analysisId="case13" /></MemoryRouter>)
  await screen.findByRole('alert'); fireEvent.click(screen.getByRole('button', { name: 'Volver a consultar' }))
  await screen.findByTestId('normalized-document')
  expect(fetcher).toHaveBeenCalledTimes(2)
  expect(fetcher.mock.calls.every(([, init]) => !init.method || init.method === 'GET')).toBe(true)
})
it('HU-13: normalización fallida conserva respuesta original y habilita consulta de estado', async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(response(state)).mockResolvedValueOnce(response({ detail: 'No se pudo guardar' }, 503)).mockResolvedValue(response({ ...state, normalization_status: 'ERROR', normalization_message: 'Error recuperable.' })); vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><InferencePanel analysisId="case13" /></MemoryRouter>)
  fireEvent.click(await screen.findByRole('button', { name: 'Validar respuesta almacenada' }))
  await waitFor(() => expect(screen.getByTestId('normalization-state')).toHaveTextContent('ERROR'))
  expect(screen.getByRole('button', { name: 'Ver respuesta técnica sin validar' })).toBeInTheDocument()
})
