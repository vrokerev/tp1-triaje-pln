import { StrictMode } from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import TextRegistration from '../src/TextRegistration'
import ContentDetail from '../src/ContentDetail'

const response = (data: unknown, status = 200) => ({ ok: status < 400, status, json: async () => data })
const record = (id: string) => ({ content_id: `content-${id}`, analysis_id: id, analysis_code: 'AN-000000000100', raw_text: 'Texto ficticio para revisión.', created_at: '2026-11-07T03:00:00Z', analysis_created_at: '2026-11-07T03:00:00Z', analysis_status: 'PENDING', content_type: 'TEXT' })
const state = (id: string) => ({ analysis_id: id, analysis_code: 'AN-000000000100', request_status: 'PENDING', transport_status: 'NOT_STARTED', can_run: true, integration_ready: true, result_available: false, provider_mode: 'CONTROLLED_PROVIDER_TEST', message: 'Pendiente.', normalized_result_available: false })

function app(id: string, processing = false) {
  return render(<StrictMode><MemoryRouter initialEntries={[processing ? { pathname: '/procesamiento', state: { automaticAnalysis: id } } : '/nuevo-analisis']}><Routes>
    <Route path="/nuevo-analisis" element={<TextRegistration />} />
    <Route path="/procesamiento" element={<ContentDetail contentId={`content-${id}`} processing />} />
    <Route path="/resultado" element={<h1>Resultado recibido y validado</h1>} />
  </Routes></MemoryRouter></StrictMode>)
}

it('registra, muestra procesamiento y abre resultado con un solo envío incluso en StrictMode', async () => {
  const id = 'automatic-success'
  let finish!: (value: unknown) => void
  const processing = new Promise(resolve => { finish = resolve })
  const fetcher = vi.fn().mockImplementation((url: string) => {
    if (url.endsWith('/contents/text')) return Promise.resolve(response(record(id), 201))
    if (url.endsWith('/run')) return processing
    if (url.endsWith('/status')) return Promise.resolve(response(state(id)))
    return Promise.resolve(response(record(id)))
  })
  vi.stubGlobal('fetch', fetcher)
  const view = app(id)
  fireEvent.change(screen.getByLabelText('Contenido textual *'), { target: { value: record(id).raw_text } })
  const button = screen.getByRole('button', { name: 'Registrar contenido' })
  fireEvent.click(button); fireEvent.click(button)
  await screen.findByRole('heading', { name: 'Procesamiento' })
  await waitFor(() => expect(fetcher.mock.calls.filter(([url]) => url.endsWith('/run'))).toHaveLength(1))
  expect(screen.getByRole('button', { name: 'Solicitud en curso…' })).toBeDisabled()
  finish(response({ ...state(id), can_run: false, normalized_result_available: true, transport_status: 'RESPONSE_RECEIVED', request_status: 'PERSISTED' }))
  await screen.findByRole('heading', { name: 'Resultado recibido y validado' })
  expect(fetcher.mock.calls.filter(([url]) => url.endsWith('/contents/text'))).toHaveLength(1)
  view.unmount()
  // Reload/back with the same handoff must not submit again, even if status is uncertain.
  app(id, true)
  await screen.findByTestId('inference-state')
  expect(fetcher.mock.calls.filter(([url]) => url.endsWith('/run'))).toHaveLength(1)
})

it('un rechazo se muestra como revisión manual y no abre un resultado ni reintenta', async () => {
  const id = 'automatic-rejected'
  const fetcher = vi.fn().mockImplementation((url: string) => Promise.resolve(
    url.endsWith('/contents/text') ? response(record(id), 201) : url.endsWith('/status') ? response(state(id)) : url.endsWith('/run') ? response({ ...state(id), can_run: false, transport_status: 'FAILED', application_status: 'MANUAL_REVIEW_REQUIRED', message: 'Azure rechazó la solicitud.' }, 502) : response(record(id))
  ))
  vi.stubGlobal('fetch', fetcher)
  app(id)
  fireEvent.change(screen.getByLabelText('Contenido textual *'), { target: { value: record(id).raw_text } })
  fireEvent.click(screen.getByRole('button', { name: 'Registrar contenido' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('requiere revisión manual')
  expect(screen.queryByRole('heading', { name: 'Resultado recibido y validado' })).not.toBeInTheDocument()
  expect(fetcher.mock.calls.filter(([url]) => url.endsWith('/run'))).toHaveLength(1)
})
