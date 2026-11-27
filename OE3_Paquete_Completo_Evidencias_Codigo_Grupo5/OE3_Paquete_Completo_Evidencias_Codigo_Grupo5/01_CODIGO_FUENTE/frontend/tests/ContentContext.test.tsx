import { fireEvent, render, screen, within } from '@testing-library/react'
import { useState } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import TextRegistration from '../src/TextRegistration'
import UrlRegistration from '../src/UrlRegistration'
import FileRegistration from '../src/FileRegistration'
import ContentDetail from '../src/ContentDetail'
import ContentContextFields, { CONTEXT_FIELDS, contextPayload, emptyContext } from '../src/ContentContextFields'

// Unit HTTP doubles only. Actual SQL, blob and HTTP/TLS proof is integration/Chromium.
const full = { context_origin: '  Fuente ficticia Perú 📰\nOrigen independiente.  ', context_author: 'Equipo ficticio Ñ', context_channel: 'Canal libre & <prueba>', context_reason: '<script>window.hu10Executed=true</script>\nMotivo de prueba.' }
const record = { content_id: 'content-test', analysis_id: 'case-test', created_by: 'user-test', raw_text: 'Texto ficticio.', created_at: '2026-11-04T18:00:00Z', analysis_status: 'PENDING', ...full }
const response = (data: unknown, status = 200) => ({ ok: status < 400, status, json: async () => data })
function field(key: keyof typeof full, scope: HTMLElement = document.body) {
  return within(scope).getByLabelText(new RegExp('^' + CONTEXT_FIELDS.find(field => field.key === key)!.label))
}
function fill(scope: HTMLElement = document.body) { for (const [key, value] of Object.entries(full)) fireEvent.change(field(key as keyof typeof full, scope), { target: { value } }) }
function textForm() { render(<MemoryRouter><TextRegistration /></MemoryRouter>); return screen.getByRole('tabpanel', { name: 'Texto' }) }

it('HU-10 CA01/02: campos libres etiquetados, opcionales y valores Unicode conservados', () => {
  function Form() { const [value, onChange] = useState(emptyContext); return <ContentContextFields prefix="unit" value={value} onChange={onChange} /> }
  render(<Form />); fill()
  for (const key of Object.keys(full) as (keyof typeof full)[]) {
    expect(field(key)).not.toBeRequired()
    expect(field(key)).toHaveValue(full[key])
  }
  expect(contextPayload({ ...full, context_author: ' \u0085\u00a0\u001c' }).context_author).toBeNull()
  expect(contextPayload({ ...full, context_author: '\ufeff' }).context_author).toBe('\ufeff')
  expect(document.querySelector('script')).toBeNull()
})

it.each(CONTEXT_FIELDS)('HU-10: límite $key impide envío sin borrar texto ni contexto', async descriptor => {
  const fetcher = vi.fn(); vi.stubGlobal('fetch', fetcher)
  const scope = textForm()
  fireEvent.change(within(scope).getByLabelText('Contenido textual *'), { target: { value: record.raw_text } })
  fireEvent.change(field(descriptor.key, scope), { target: { value: 'x'.repeat(descriptor.limit + 1) } })
  fireEvent.click(within(scope).getByRole('button', { name: 'Registrar contenido' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('admite hasta')
  expect(field(descriptor.key, scope)).toHaveAttribute('aria-invalid', 'true')
  expect(fetcher).not.toHaveBeenCalled()
})

it('HU-10 texto: fallo/doble clic/reintento mantiene contexto y clave; nuevo registro limpia campos', async () => {
  const fetcher = vi.fn().mockRejectedValueOnce(new TypeError('network')).mockResolvedValue(response(record, 201))
  vi.stubGlobal('fetch', fetcher); const scope = textForm(); fill(scope)
  fireEvent.change(within(scope).getByLabelText('Contenido textual *'), { target: { value: record.raw_text } })
  const send = within(scope).getByRole('button', { name: 'Registrar contenido' })
  fireEvent.click(send); fireEvent.click(send)
  await screen.findByRole('alert')
  expect(field('context_reason', scope)).toHaveValue(full.context_reason)
  fireEvent.click(send); await screen.findByText('Contenido registrado correctamente. Análisis de PLN pendiente.')
  const first = JSON.parse(fetcher.mock.calls[0][1].body), second = JSON.parse(fetcher.mock.calls[1][1].body)
  for (const key of Object.keys(full) as (keyof typeof full)[]) expect(second[key]).toBe(full[key])
  expect(first.idempotency_key).toBe(second.idempotency_key)
  fireEvent.click(screen.getByRole('button', { name: 'Registrar otro contenido' }))
  for (const key of Object.keys(full) as (keyof typeof full)[]) expect(field(key, scope)).toHaveValue('')
})

it('HU-10: modificar contexto tras un envío fallido genera una nueva intención sin sobrescribir', async () => {
  const fetcher = vi.fn().mockRejectedValueOnce(new TypeError('network')).mockResolvedValue(response(record, 201))
  vi.stubGlobal('fetch', fetcher); const scope = textForm(); fill(scope)
  fireEvent.change(within(scope).getByLabelText('Contenido textual *'), { target: { value: record.raw_text } })
  fireEvent.click(within(scope).getByRole('button', { name: 'Registrar contenido' })); await screen.findByRole('alert')
  fireEvent.change(field('context_author', scope), { target: { value: 'Otro autor ficticio' } })
  fireEvent.click(within(scope).getByRole('button', { name: 'Registrar contenido' })); await screen.findByText('Contenido registrado correctamente. Análisis de PLN pendiente.')
  expect(JSON.parse(fetcher.mock.calls[0][1].body).idempotency_key).not.toBe(JSON.parse(fetcher.mock.calls[1][1].body).idempotency_key)
})

it('HU-10 E2: contexto parcial conserva origen/motivo y envía null para ausencias', async () => {
  const fetcher = vi.fn().mockResolvedValue(response(record, 201)); vi.stubGlobal('fetch', fetcher)
  const scope = textForm()
  fireEvent.change(within(scope).getByLabelText('Contenido textual *'), { target: { value: record.raw_text } })
  fireEvent.change(field('context_origin', scope), { target: { value: full.context_origin } })
  fireEvent.change(field('context_reason', scope), { target: { value: full.context_reason } })
  fireEvent.click(within(scope).getByRole('button', { name: 'Registrar contenido' })); await screen.findByText('Contenido registrado correctamente. Análisis de PLN pendiente.')
  const sent = JSON.parse(fetcher.mock.calls[0][1].body)
  expect(sent.context_origin).toBe(full.context_origin); expect(sent.context_reason).toBe(full.context_reason)
  expect(sent.context_author).toBeNull(); expect(sent.context_channel).toBeNull()
})

it.each(['READY', 'FAILED'])('HU-10 enlace: recuperación %s mantiene contexto; automático/manual conserva procedencia', async status => {
  const extracted = { status, message: 'Resultado controlado.', text: status === 'READY' ? 'Texto automático.' : null, extraction_receipt: 'unit-receipt' }
  const fetcher = vi.fn().mockResolvedValueOnce(response(extracted)).mockResolvedValueOnce(response(record, 201)); vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><UrlRegistration /></MemoryRouter>); fill()
  fireEvent.change(screen.getByLabelText('URL de la fuente *'), { target: { value: 'https://example.org/real' } })
  fireEvent.change(screen.getByLabelText('Texto asociado *'), { target: { value: record.raw_text } })
  fireEvent.click(screen.getByRole('button', { name: 'Recuperar texto del enlace' }))
  await screen.findByText(/Resultado controlado/)
  if (status === 'READY') fireEvent.click(screen.getByRole('button', { name: 'Usar texto recuperado' }))
  expect(field('context_origin')).toHaveValue(full.context_origin)
  fireEvent.click(screen.getByRole('button', { name: 'Registrar enlace' }))
  await screen.findByText(/Enlace registrado correctamente/)
  const sent = JSON.parse(fetcher.mock.calls[1][1].body)
  expect(sent.context_origin).toBe(full.context_origin)
  expect(sent.text_origin).toBe(status === 'READY' ? 'AUTOMATIC' : 'MANUAL')
  expect(sent.source_url).toBe('https://example.org/real')
})

it('HU-10 archivo: FormData conserva selección/contexto en fallo y reintento usa misma clave', async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(response({ max_bytes: 100000, extensions: ['.pdf'] })).mockRejectedValueOnce(new TypeError('network')).mockResolvedValueOnce(response(record, 201)); vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><FileRegistration /></MemoryRouter>)
  await screen.findByText(/Máximo/); fill()
  const source = new File(['original binary fixture'], 'prueba.pdf', { type: 'application/pdf' })
  fireEvent.change(screen.getByLabelText('Archivo o imagen *'), { target: { files: [source] } })
  fireEvent.click(screen.getByRole('button', { name: 'Adjuntar y registrar caso' })); await screen.findByRole('alert')
  expect(field('context_reason')).toHaveValue(full.context_reason)
  fireEvent.click(screen.getByRole('button', { name: 'Adjuntar y registrar caso' })); await screen.findByText(/Archivo registrado correctamente/)
  const first = fetcher.mock.calls[1][1].body as FormData, second = fetcher.mock.calls[2][1].body as FormData
  expect(first.get('idempotency_key')).toBe(second.get('idempotency_key'))
  expect(JSON.parse(second.get('context_json') as string).context_origin).toBe(full.context_origin)
  expect((second.get('file') as File).size).toBe(source.size)
})

it('HU-10: cambiar de modalidad conserva contextos independientes', () => {
  const scope = textForm(); fill(scope)
  fireEvent.click(screen.getByRole('tab', { name: 'Enlace' }))
  const url = screen.getByRole('tabpanel', { name: 'Enlace' })
  expect(field('context_origin', url)).toHaveValue('')
  fireEvent.change(field('context_origin', url), { target: { value: 'Origen del enlace' } })
  fireEvent.click(screen.getByRole('tab', { name: 'Texto' }))
  expect(field('context_origin', scope)).toHaveValue(full.context_origin)
})

it.each([true, false])('HU-10 CA04: detalle seguro y ausencia histórica sin valores inventados (%s)', async supplied => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({ ...record, ...Object.fromEntries(Object.keys(full).map(key => [key, supplied ? full[key as keyof typeof full] : null])) })))
  render(<MemoryRouter><ContentDetail contentId="content-test" /></MemoryRouter>)
  await screen.findByRole('heading', { name: 'Información de contexto' })
  for (const key of Object.keys(full) as (keyof typeof full)[]) expect(screen.getByTestId(`stored-${key}`).textContent).toBe(supplied ? full[key] : 'No especificado')
  expect(document.querySelector('dd script')).toBeNull()
})
