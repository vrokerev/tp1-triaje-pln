import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import UrlRegistration, { validWebUrl } from '../src/UrlRegistration'

// HTTP doubles exercise UI states only; HTTP/TLS/PG proof is in backend + Chromium suites.
const url = 'https://article-hu08.example.org/article'
const extracted = { status: 'READY', message: 'Texto recuperado.', text: 'Texto automático Perú.', extraction_receipt: 'test-receipt' }
const record = { content_id: 'content-test', analysis_id: 'case-test', text_origin: 'MANUAL', analysis_status: 'PENDING' }
function mount() { render(<MemoryRouter><UrlRegistration /></MemoryRouter>) }
function fillUrl(value = url) { fireEvent.change(screen.getByLabelText('URL de la fuente *'), { target: { value } }) }
function fillText(value = 'Texto manual conservado.') { fireEvent.change(screen.getByLabelText('Texto asociado *'), { target: { value } }) }
const response = (data: unknown, status = 200) => ({ ok: true, status, json: async () => data })

it.each(['', 'ftp://example.org', 'malformada', 'https://usuario:secreto@example.org', 'https://example.org/ query', 'https://example.org/%zz'])('HU-08 CA01/05: rechaza URL inválida antes de enviar (%#)', async value => {
  const fetcher = vi.fn(); vi.stubGlobal('fetch', fetcher); mount(); fillUrl(value)
  fireEvent.click(screen.getByRole('button', { name: 'Recuperar texto del enlace' }))
  expect(await screen.findByRole('alert')).toHaveTextContent(/URL HTTP o HTTPS/)
  expect(fetcher).not.toHaveBeenCalled()
})

it('HU-08: acepta HTTP/HTTPS Unicode y valida texto obligatorio', async () => {
  expect(validWebUrl('https://perú.example.org/á?tema=Ñ')).toBe(true)
  expect(validWebUrl('http://example.org/')).toBe(true)
  expect(validWebUrl('https://example.org/\nquery')).toBe(false)
  const fetcher = vi.fn(); vi.stubGlobal('fetch', fetcher); mount(); fillUrl()
  fireEvent.click(screen.getByRole('button', { name: 'Registrar enlace' }))
  expect(await screen.findByRole('alert')).toHaveTextContent(/texto asociado es obligatorio/)
  expect(fetcher).not.toHaveBeenCalled()
})

it('HU-08: una recuperación tardía nunca reemplaza texto manual; adopción explícita', async () => {
  let finish!: (value: unknown) => void
  vi.stubGlobal('fetch', vi.fn(() => new Promise(resolve => { finish = resolve })))
  mount(); fillUrl(); fillText()
  fireEvent.click(screen.getByRole('button', { name: 'Recuperar texto del enlace' }))
  fillText('Texto editado durante recuperación.')
  finish(response(extracted))
  await screen.findByTestId('extraction-preview')
  expect(screen.getByLabelText('Texto asociado *')).toHaveValue('Texto editado durante recuperación.')
  fireEvent.click(screen.getByRole('button', { name: 'Usar texto recuperado' }))
  expect(screen.getByLabelText('Texto asociado *')).toHaveValue(extracted.text)
  fillUrl(url + '?otra=fuente')
  expect(screen.getByLabelText('Texto asociado *')).toHaveValue('')
  expect(screen.getByText(/La URL cambió/)).toBeInTheDocument()
  expect(screen.queryByTestId('extraction-preview')).not.toBeInTheDocument()
})

it('HU-08: cambiar URL aborta e invalida respuesta tardía conservando texto manual', async () => {
  let finish!: (value: unknown) => void
  vi.stubGlobal('fetch', vi.fn(() => new Promise(resolve => { finish = resolve })))
  mount(); fillUrl(); fillText()
  fireEvent.click(screen.getByRole('button', { name: 'Recuperar texto del enlace' }))
  fillUrl(url + '?otra=fuente'); finish(response(extracted))
  await waitFor(() => expect(screen.getByRole('button', { name: 'Recuperar texto del enlace' })).toBeEnabled())
  expect(screen.getByLabelText('Texto asociado *')).toHaveValue('Texto manual conservado.')
  expect(screen.queryByTestId('extraction-preview')).not.toBeInTheDocument()
})

it.each(['FAILED', 'NO_TEXT'])('HU-08 CA04: %s permite fallback sin borrar el texto', async status => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(response({ status, message: 'Puede aportar texto manual.', text: null })).mockResolvedValueOnce(response(record, 201)))
  mount(); fillUrl(); fillText()
  fireEvent.click(screen.getByRole('button', { name: 'Recuperar texto del enlace' }))
  await screen.findByText(/Puede aportar texto manual/)
  expect(screen.getByLabelText('Texto asociado *')).toHaveValue('Texto manual conservado.')
  fireEvent.click(screen.getByRole('button', { name: 'Registrar enlace' }))
  await screen.findByText(/Enlace registrado correctamente/)
  expect(screen.getByText(/no se afirma extracción automática/)).toBeInTheDocument()
})

it('HU-08: edición transforma automático en manual; doble clic y reintento conservan clave', async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(response(extracted)).mockRejectedValueOnce(new TypeError('network')).mockResolvedValueOnce(response(record, 201))
  vi.stubGlobal('fetch', fetcher); mount(); fillUrl()
  fireEvent.click(screen.getByRole('button', { name: 'Recuperar texto del enlace' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Usar texto recuperado' }))
  fillText('Edición manual revisada.')
  const send = screen.getByRole('button', { name: 'Registrar enlace' })
  fireEvent.click(send); fireEvent.click(send)
  await screen.findByRole('alert')
  expect(screen.getByLabelText('Texto asociado *')).toHaveValue('Edición manual revisada.')
  fireEvent.click(send); await screen.findByText(/Enlace registrado correctamente/)
  const requests = fetcher.mock.calls.slice(1).map(call => JSON.parse(call[1].body))
  expect(requests).toHaveLength(2)
  expect(requests[0].idempotency_key).toBe(requests[1].idempotency_key)
  expect(requests[0].text_origin).toBe('MANUAL')
  expect(requests[0].extraction_receipt).toBeNull()
})
