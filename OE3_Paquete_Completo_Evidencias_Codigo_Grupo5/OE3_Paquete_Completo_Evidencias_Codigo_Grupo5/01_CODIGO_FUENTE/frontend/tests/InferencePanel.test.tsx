// UI-only HTTP doubles. Real PostgreSQL and controlled external HTTP are tested separately.
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import InferencePanel from '../src/InferencePanel'

const initial = { analysis_id: 'case-12', analysis_code: 'AN-000000000012', request_status: 'PENDING', transport_status: 'NOT_STARTED', integration_ready: true, provider_mode: 'CONTROLLED_PROVIDER_TEST', can_run: true, message: 'Caso pendiente de solicitud de PLN.', result_available: false }
const received = { ...initial, can_run: false, request_status: 'REQUESTED', transport_status: 'RESPONSE_RECEIVED', result_available: true, message: 'Respuesta técnica recibida. Pendiente de normalización HU-13.', model_name: 'Phi-4-mini-instruct', prompt_version: 'tp1-triage-v1' }
const response = (data: unknown, status = 200) => ({ ok: status < 400, status, json: async () => data })

it('muestra el estado estructurado de rechazo sin perder el caso ni repetir el POST', async () => {
  const failed = { ...initial, application_status: 'MANUAL_REVIEW_REQUIRED', requires_human_review: true,
    can_run: false, transport_status: 'FAILED', message: 'El proveedor rechazó la solicitud.', result_available: false }
  const fetcher = vi.fn().mockResolvedValueOnce(response(initial)).mockResolvedValue(response(failed, 502))
  vi.stubGlobal('fetch', fetcher)
  render(<InferencePanel analysisId="case-12" />)
  const button = await screen.findByRole('button', { name: 'Solicitar procesamiento' })
  await waitFor(() => expect(button).toBeEnabled()); fireEvent.click(button)
  expect(await screen.findByRole('alert')).toHaveTextContent('requiere revisión manual')
  expect(screen.getByTestId('inference-state')).toHaveTextContent('FAILED')
  expect(fetcher.mock.calls.filter(([, init]) => init.method === 'POST')).toHaveLength(1)
  expect(screen.getByRole('button', { name: 'Solicitar procesamiento' })).toBeDisabled()
})

it('HU-18: muestra reintento solo para un fallo recuperable y conserva el análisis', async () => {
  const failed = { ...initial, can_run: false, can_retry: true, transport_status: 'FAILED', request_status: 'PENDING', error_code: 'PROVIDER_TIMEOUT', message: 'Se agotó el tiempo de espera.' }
  const retried = { ...failed, can_retry: false, transport_status: 'RESPONSE_RECEIVED', request_status: 'REQUESTED', result_available: true, message: 'Respuesta técnica recibida.' }
  const fetcher = vi.fn().mockResolvedValueOnce(response(failed)).mockResolvedValue(response(retried)); vi.stubGlobal('fetch', fetcher)
  render(<InferencePanel analysisId="case-12" />)
  const retryButton = await screen.findByRole('button', { name: 'Reintentar procesamiento' })
  fireEvent.click(retryButton)
  await screen.findByText(/Respuesta técnica recibida/)
  expect(fetcher.mock.calls[1][0]).toContain('/case-12/retry')
  expect(fetcher.mock.calls[1][1].method).toBe('POST')
  expect(screen.getByTestId('inference-state')).toHaveTextContent('RESPONSE_RECEIVED')
})

it('HU-20: muestra indicador durante solicitud y lo retira al recibir respuesta', async () => {
  let finish!: (value: unknown) => void
  const pending = new Promise(resolve => { finish = resolve })
  const fetcher = vi.fn().mockResolvedValueOnce(response(initial)).mockImplementationOnce(() => pending); vi.stubGlobal('fetch', fetcher)
  render(<InferencePanel analysisId="case-12" />)
  const button = await screen.findByRole('button', { name: 'Solicitar procesamiento' })
  fireEvent.click(button)
  expect(screen.getByTestId('processing-indicator')).toHaveTextContent('Procesando el análisis')
  expect(screen.getByRole('region', { name: /Integración de PLN/ })).toHaveAttribute('aria-busy', 'true')
  finish(response(received))
  await screen.findByText(/Modelo configurado/)
  expect(screen.queryByTestId('processing-indicator')).not.toBeInTheDocument()
})

it('HU-12: abrir o recargar solo consulta estado y nunca invoca PLN', async () => {
  const fetcher = vi.fn().mockResolvedValue(response(initial)); vi.stubGlobal('fetch', fetcher)
  const view = render(<InferencePanel analysisId="case-12" />)
  expect(await screen.findByTestId('inference-state')).toHaveTextContent('NOT_STARTED')
  expect(screen.getByText(/SIN INFERENCIA REAL/)).toBeInTheDocument()
  expect(fetcher).toHaveBeenCalledTimes(1)
  expect(fetcher.mock.calls[0][0]).toContain('/case-12/status')
  expect(fetcher.mock.calls[0][1]).toMatchObject({ credentials: 'include', cache: 'no-store' })
  view.unmount()
})

it('HU-12: configuración ausente muestra bloqueo y no habilita llamadas', async () => {
  const fetcher = vi.fn().mockResolvedValue(response({ ...initial, integration_ready: false, can_run: false, message: 'Configuración requerida' })); vi.stubGlobal('fetch', fetcher)
  render(<InferencePanel analysisId="case-12" />)
  await screen.findByText(/Integración externa no configurada/)
  expect(screen.getByRole('button', { name: 'Solicitar procesamiento' })).toBeDisabled()
  fireEvent.click(screen.getByRole('button', { name: 'Solicitar procesamiento' }))
  expect(fetcher).toHaveBeenCalledTimes(1)
})

it('HU-12: doble clic inicia un solo POST vacío sin control de proveedor del navegador', async () => {
  let finish!: (value: unknown) => void
  const pending = new Promise(resolve => { finish = resolve })
  const fetcher = vi.fn().mockResolvedValueOnce(response(initial)).mockImplementation(() => pending); vi.stubGlobal('fetch', fetcher)
  render(<InferencePanel analysisId="case-12" />)
  const button = await screen.findByRole('button', { name: 'Solicitar procesamiento' })
  await waitFor(() => expect(button).toBeEnabled())
  fireEvent.click(button); fireEvent.click(button)
  expect(fetcher.mock.calls.filter(([, init]) => init.method === 'POST')).toHaveLength(1)
  expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({})
  expect(screen.getByRole('button', { name: 'Solicitud en curso…' })).toBeDisabled()
  finish(response(received))
  await screen.findByText(/Modelo configurado: Phi-4-mini-instruct/)
  expect(screen.getByRole('button', { name: 'Solicitar procesamiento' })).toBeDisabled()
})

it('HU-12: salida técnica se solicita explícitamente y HTML queda como texto', async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(response(received)).mockResolvedValue(response({ ...received, normalized: false, unvalidated_output: '<script>bad()</script> DATO CONTROLADO' })); vi.stubGlobal('fetch', fetcher)
  const { container } = render(<InferencePanel analysisId="case-12" />)
  const button = await screen.findByRole('button', { name: 'Ver respuesta técnica sin validar' })
  expect(fetcher).toHaveBeenCalledTimes(1)
  fireEvent.click(button)
  expect(await screen.findByText('<script>bad()</script> DATO CONTROLADO')).toBeInTheDocument()
  expect(container.querySelector('script')).toBeNull()
  expect(screen.getByText(/Salida no validada/)).toBeInTheDocument()
})

it.each([401, 403, 404, 429, 502, 503, 504])('HU-12: fallo HTTP %i conserva caso y permite consultar estado sin reenviar', async code => {
  const failed = { ...initial, can_run: false, transport_status: 'FAILED', request_status: 'FAILED', message: 'Fallo controlado del proveedor. Caso conservado.' }
  const fetcher = vi.fn().mockResolvedValueOnce(response(initial)).mockResolvedValueOnce(response(failed, code)).mockResolvedValue(response(failed)); vi.stubGlobal('fetch', fetcher)
  render(<InferencePanel analysisId="case-12" />)
  const button = await screen.findByRole('button', { name: 'Solicitar procesamiento' })
  await waitFor(() => expect(button).toBeEnabled()); fireEvent.click(button)
  expect(await screen.findByRole('alert')).toBeInTheDocument()
  await waitFor(() => expect(screen.getByTestId('inference-state')).toHaveTextContent('FAILED'))
  expect(fetcher.mock.calls.filter(([, init]) => init.method === 'POST')).toHaveLength(1)
})

it('HU-12: error de red de consulta no fabrica un estado exitoso', async () => {
  const fetcher = vi.fn().mockRejectedValueOnce(new TypeError('network')).mockResolvedValue(response(initial))
  vi.stubGlobal('fetch', fetcher)
  render(<InferencePanel analysisId="case-12" />)
  expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo consultar')
  expect(screen.queryByRole('button', { name: 'Solicitar procesamiento' })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Consultar estado técnico' }))
  expect(await screen.findByTestId('inference-state')).toHaveTextContent('NOT_STARTED')
  expect(fetcher.mock.calls.filter(([, init]) => init.method === 'POST')).toHaveLength(0)
})

it('HU-12: respuesta de estado inesperada no habilita procesamiento', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({})))
  render(<InferencePanel analysisId="case-12" />)
  await screen.findByRole('alert')
  expect(screen.queryByTestId('inference-state')).not.toBeInTheDocument()
})
