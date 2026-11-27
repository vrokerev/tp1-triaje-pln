import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import TextRegistration from '../src/TextRegistration'
import ContentDetail from '../src/ContentDetail'

// Dobles HTTP solo para validaciones/estados de UI. PostgreSQL se acredita en integración/E2E.
const record = { content_id: 'content-test-id', analysis_id: 'case-test-id', created_by: 'user-test', raw_text: 'Texto controlado', created_at: '2026-11-04T15:00:00Z', analysis_status: 'PENDING' }
function form() { render(<MemoryRouter><TextRegistration /></MemoryRouter>) }

it.each(['', ' \n\t ', 'a'.repeat(100_001), 'texto\0inválido'])('HU-07 CA02: rechaza entrada inválida antes de enviar (%#)', async raw => {
  const fetcher = vi.fn()
  vi.stubGlobal('fetch', fetcher)
  form()
  fireEvent.change(screen.getByLabelText('Contenido textual *'), { target: { value: raw } })
  fireEvent.click(screen.getByRole('button', { name: 'Registrar contenido' }))
  expect(await screen.findByRole('alert')).toBeInTheDocument()
  expect(fetcher).not.toHaveBeenCalled()
})

it('HU-07: conserva texto, limita clics y confirma únicamente al recibir respuesta', async () => {
  let finish!: (response: unknown) => void
  const fetcher = vi.fn().mockImplementation(() => new Promise(resolve => { finish = resolve }))
  vi.stubGlobal('fetch', fetcher)
  form()
  const raw = '  Perú, ¿qué ocurrió? 📰\nSegunda línea. '
  fireEvent.change(screen.getByLabelText('Contenido textual *'), { target: { value: raw } })
  const submit = screen.getByRole('button', { name: 'Registrar contenido' })
  fireEvent.click(submit)
  fireEvent.click(submit)
  expect(submit).toBeDisabled()
  expect(screen.getByLabelText('Contenido textual *')).toHaveValue(raw)
  expect(screen.queryByText('Contenido registrado correctamente. Análisis de PLN pendiente.')).not.toBeInTheDocument()
  finish({ ok: true, status: 201, json: async () => ({ ...record, raw_text: raw }) })
  await screen.findByText('Contenido registrado correctamente. Análisis de PLN pendiente.')
  expect(fetcher).toHaveBeenCalledOnce()
  expect(JSON.parse(fetcher.mock.calls[0][1].body).raw_text).toBe(raw)
  expect(screen.getByRole('link', { name: 'Abrir contenido registrado' })).toHaveAttribute('href', '/contenidos/content-test-id')
  expect(screen.getByRole('link', { name: 'Continuar al procesamiento' })).toHaveAttribute('href', '/procesamiento?contenido=content-test-id')
})

it('HU-07: un fallo de red conserva el texto y el reintento utiliza la misma clave', async () => {
  const fetcher = vi.fn().mockRejectedValueOnce(new TypeError('network')).mockResolvedValue({ ok: true, status: 200, json: async () => record })
  vi.stubGlobal('fetch', fetcher)
  form()
  fireEvent.change(screen.getByLabelText('Contenido textual *'), { target: { value: record.raw_text } })
  fireEvent.click(screen.getByRole('button', { name: 'Registrar contenido' }))
  await screen.findByRole('alert')
  expect(screen.getByLabelText('Contenido textual *')).toHaveValue(record.raw_text)
  fireEvent.click(screen.getByRole('button', { name: 'Registrar contenido' }))
  await screen.findByText('Contenido registrado correctamente. Análisis de PLN pendiente.')
  const bodies = fetcher.mock.calls.map(call => JSON.parse(call[1].body))
  expect(bodies[0].idempotency_key).toBe(bodies[1].idempotency_key)
})

it('HU-07: otro registro intencional genera una nueva clave aunque el texto sea idéntico', async () => {
  const fetcher = vi.fn().mockResolvedValue({ ok: true, status: 201, json: async () => record })
  vi.stubGlobal('fetch', fetcher)
  form()
  for (let index = 0; index < 2; index++) {
    fireEvent.change(screen.getByLabelText('Contenido textual *'), { target: { value: record.raw_text } })
    fireEvent.click(screen.getByRole('button', { name: 'Registrar contenido' }))
    await screen.findByText('Contenido registrado correctamente. Análisis de PLN pendiente.')
    if (index === 0) fireEvent.click(screen.getByRole('button', { name: 'Registrar otro contenido' }))
  }
  const bodies = fetcher.mock.calls.map(call => JSON.parse(call[1].body))
  expect(bodies[0].raw_text).toBe(bodies[1].raw_text)
  expect(bodies[0].idempotency_key).not.toBe(bodies[1].idempotency_key)
})

it('HU-07: conserva el formulario ante un 503 de presentación', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 503 }))
  form()
  fireEvent.change(screen.getByLabelText('Contenido textual *'), { target: { value: record.raw_text } })
  fireEvent.click(screen.getByRole('button', { name: 'Registrar contenido' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo confirmar')
  expect(screen.getByLabelText('Contenido textual *')).toHaveValue(record.raw_text)
})

it('HU-07: la consulta recupera el texto desde HTTP y lo presenta sin interpretar HTML', async () => {
  const raw = '<script>window.example=true</script>\nTexto & tildes: áéíóú.'
  const fetcher = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({ ...record, raw_text: raw }) })
  vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><ContentDetail contentId={record.content_id} /></MemoryRouter>)
  expect((await screen.findByTestId('registered-text')).textContent).toBe(raw)
  expect(document.querySelector('pre script')).toBeNull()
  expect(fetcher.mock.calls[0][0]).toContain('/contents/content-test-id')
})

it('HU-07: 404 no muestra texto y permite volver a consultar', async () => {
  const fetcher = vi.fn().mockResolvedValue({ ok: false, status: 404 })
  vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><ContentDetail contentId="missing" /></MemoryRouter>)
  await screen.findByRole('alert')
  expect(screen.queryByTestId('registered-text')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Volver a consultar' }))
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2))
})
