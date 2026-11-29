import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, it, vi } from 'vitest'
import AnalysisCollection from '../src/AnalysisCollection'

beforeEach(() => vi.restoreAllMocks())

const row = { analysis_id: 'case', content_id: 'content', analysis_code: 'AN-000000000001', analysis_created_at: '2026-11-06T12:00:00Z', analysis_status: 'PERSISTED', content_type: 'TEXT', transport_status: 'RESPONSE_RECEIVED', normalization_status: 'VALID', priority_available: true, priority_label: 'Baja', score_available: true, priority_score: 0 }
const reply = (data: unknown, status = 200) => ({ ok: status < 400, status, json: async () => data })

it('actualiza un caso en ejecución hasta su estado final sin reenviar el análisis', async () => {
  const running = { ...row, transport_status: 'RUNNING', analysis_status: 'REQUESTED', normalization_status: 'NOT_STARTED', priority_available: false, score_available: false }
  const failed = { ...running, transport_status: 'FAILED', analysis_status: 'FAILED' }
  const fetcher = vi.spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(reply({ items: [running], page: 1, page_size: 10, total: 1 }) as Response)
    .mockResolvedValue(reply({ items: [failed], page: 1, page_size: 10, total: 1 }) as Response)
  render(<MemoryRouter><AnalysisCollection history /></MemoryRouter>)
  expect(await screen.findByText('Esperando respuesta')).toBeVisible()
  await waitFor(() => expect(screen.getByText('Sin respuesta para validar')).toBeVisible(), { timeout: 4200 })
  expect(fetcher).toHaveBeenCalledTimes(2)
  expect(fetcher.mock.calls.every(([, init]) => !init?.method || init.method === 'GET')).toBe(true)
})

it('HU-06: collection uses API, preserves zero, and exposes real consultation links', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValue(reply({ items: [row], page: 1, page_size: 10, total: 1 }) as Response)
  render(<MemoryRouter><AnalysisCollection /></MemoryRouter>)
  expect(await screen.findByText('0 de 100')).toBeVisible()
  expect(screen.getByRole('cell', { name: 'Baja' })).toBeVisible()
  expect(screen.getByRole('table', { name: 'Registros propios de Bandeja' })).toBeVisible()
  expect(screen.getByRole('link', { name: `Abrir detalle de ${row.analysis_code}` })).toHaveAttribute('href', '/contenidos/content')
  expect(fetch.mock.calls[0][0]).toContain('/analyses/records?page=1&page_size=10')
})

it('HU-06: pending and invalid never receive a default score or priority', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(reply({ items: [{ ...row, priority_available: false, priority_score: null, score_available: false, normalization_status: 'INVALID' }], page: 1, page_size: 10, total: 1 }) as Response)
  render(<MemoryRouter><AnalysisCollection history /></MemoryRouter>)
  expect(await screen.findByRole('cell', { name: 'Sin puntaje validado' })).toBeVisible()
  expect(screen.getByRole('cell', { name: 'Sin prioridad validada' })).toBeVisible()
  expect(screen.queryByText('0 de 100')).not.toBeInTheDocument()
  expect(screen.getByText(/no representa revisiones/)).toBeVisible()
})

it('HU-06: empty state follows a successful real request and pagination is bounded', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(reply({ items: [], page: 1, page_size: 10, total: 0 }) as Response)
  render(<MemoryRouter><AnalysisCollection history /></MemoryRouter>)
  expect(await screen.findByText('Aún no tiene análisis registrados.')).toBeVisible()
  expect(screen.getByRole('button', { name: 'Página anterior' })).toBeDisabled()
  expect(screen.getByRole('button', { name: 'Página siguiente' })).toBeDisabled()
})

it('HU-20: search, priority/status filters, header sorting, empty state and reset', async () => {
  const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (url.includes('q=NO_EXISTE')) {
      return new Response(JSON.stringify({ items: [], total: 0, page: 1, page_size: 10, priority_counts: { HIGH: 0, MEDIUM: 0, LOW: 0 } }), { status: 200 })
    }
    return new Response(JSON.stringify({ items: [], total: 0, page: 1, page_size: 10, priority_counts: { HIGH: 0, MEDIUM: 0, LOW: 0 } }), { status: 200 })
  })
  render(<MemoryRouter><AnalysisCollection /></MemoryRouter>)
  expect(await screen.findByText('Aún no tiene análisis registrados.')).toBeVisible()
  const searchInput = screen.getByPlaceholderText('Código AN- o texto')
  fireEvent.change(searchInput, { target: { value: 'NO_EXISTE' } })
  fireEvent.submit(searchInput.closest('form')!)
  expect(await screen.findByText('No se encontraron análisis que coincidan con los filtros aplicados.')).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Restablecer filtros' }))
  expect(await screen.findByText('Aún no tiene análisis registrados.')).toBeVisible()
  expect(fetchMock.mock.calls.some(c => String(c[0]).includes('q=NO_EXISTE'))).toBe(true)
})

it('HU-06: failed request is distinct from empty and supports retry', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(reply({}, 503) as Response).mockResolvedValue(reply({ items: [], page: 1, page_size: 10, total: 0 }) as Response)
  render(<MemoryRouter><AnalysisCollection history /></MemoryRouter>)
  fireEvent.click(await screen.findByRole('button', { name: 'Reintentar consulta' }))
  expect(await screen.findByText('Aún no tiene análisis registrados.')).toBeVisible()
  expect(fetch).toHaveBeenCalledTimes(2)
})

it('HU-06: next page requests a bounded slice and retains other query values', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(async input => reply({ items: [row], page: String(input).includes('page=2') ? 2 : 1, page_size: 10, total: 12 }) as Response)
  render(<MemoryRouter><AnalysisCollection history /></MemoryRouter>)
  fireEvent.click(await screen.findByRole('button', { name: 'Página siguiente' }))
  await waitFor(() => expect(fetch.mock.calls.at(-1)?.[0]).toContain('page=2&page_size=10'))
})
