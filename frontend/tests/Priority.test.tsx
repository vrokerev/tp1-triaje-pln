// HTTP doubles isolate UI behavior. Persistence, permissions and provider HTTP have separate real-service tests.
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import PriorityCard from '../src/PriorityCard'
import type { PriorityPresentation } from '../src/PriorityCard'
import NormalizedResult from '../src/NormalizedResult'
import AnalysisLookup from '../src/AnalysisLookup'

const message = 'Prioridad recomendada para revisión humana. No representa una verificación de veracidad.'
const projection: PriorityPresentation = { priority_available: true, priority_level: 'HIGH', priority_label: 'Alta', priority_message: message, priority_provider_mode: 'CONTROLLED_PROVIDER_TEST' }
const identity = { analysis_id: 'case14', content_id: 'content14', analysis_code: 'AN-000000000014', analysis_created_at: '2026-11-04T12:00:00Z', analysis_status: 'PERSISTED', request_status: 'PERSISTED' }
const response = (body: unknown, status = 200) => ({ ok: status < 400, status, json: async () => body })

it.each([['HIGH','Alta'],['MEDIUM','Media'],['LOW','Baja']] as const)('HU-14: muestra una sola etiqueta %s / %s y su significado humano', (level, label) => {
  render(<PriorityCard value={{ ...projection, priority_level: level, priority_label: label }} />)
  expect(screen.getAllByTestId('recommended-priority')).toHaveLength(1)
  expect(screen.getByTestId('recommended-priority')).toHaveTextContent(label)
  expect(screen.getByText(message)).toBeInTheDocument()
  expect(screen.getByText(/SIN INFERENCIA REAL/)).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'Prioridad recomendada' })).toBeInTheDocument()
})

it.each([{}, { ...projection, priority_available: false }, { ...projection, priority_label: null }, { ...projection, priority_level: null }])('HU-14: nunca fabrica una etiqueta ausente o inhabilitada', value => {
  render(<PriorityCard value={value} />)
  expect(screen.queryByTestId('recommended-priority')).not.toBeInTheDocument()
  expect(screen.getByRole('status')).toHaveTextContent('Sin prioridad disponible')
})

it('HU-14: Resultado muestra Baja desde API aunque el score técnico sea 100; no escribe ni infiere', async () => {
  const fetcher = vi.fn().mockResolvedValue(response({ ...identity, ...projection, priority_level: 'LOW', priority_label: 'Baja', priority_score: 100, normalization_status: 'VALID', indicators: [] }))
  vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><NormalizedResult analysisId="case14" /></MemoryRouter>)
  expect(await screen.findByTestId('recommended-priority')).toHaveTextContent('Baja')
  expect(screen.getByRole('heading', { name: 'Resultado del análisis' })).toBeInTheDocument()
  const summary = screen.getByText('Inspeccionar campos técnicos de HU-13')
  expect(summary.closest('details')).not.toHaveAttribute('open')
  fireEvent.click(summary)
  expect(summary.closest('details')).toHaveAttribute('open')
  expect(screen.getByTestId('normalized-document')).toHaveTextContent('"priority_score": 100')
  expect(fetcher).toHaveBeenCalledTimes(1)
  expect(fetcher.mock.calls[0][0]).toContain('/normalized-result')
})

it.each(['PENDING','REQUESTED','RESPONSE_RECEIVED','INVALID','ERROR','FAILED'])('HU-14: Resultado consulta estado %s sin prioridad ni score por defecto', async status => {
  const fetcher = vi.fn().mockResolvedValueOnce(response({},409)).mockResolvedValue(response({ ...identity, ...projection, normalization_status: status, request_status: status === 'PENDING' ? 'PENDING' : 'FAILED', priority_available: false, priority_level: null, priority_label: null, priority_message: 'Prioridad no disponible. Caso conservado.' }))
  vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><NormalizedResult analysisId="case14" /></MemoryRouter>)
  expect(await screen.findByText(`Estado de normalización: ${status}`)).toBeInTheDocument()
  expect(screen.queryByTestId('recommended-priority')).not.toBeInTheDocument()
  expect(screen.queryByTestId('normalized-document')).not.toBeInTheDocument()
  expect(screen.getByTestId('analysis-code')).toHaveTextContent(identity.analysis_code)
  expect(screen.getByRole('link', { name: 'Abrir contenido registrado' })).toHaveAttribute('href','/contenidos/content14')
  expect(fetcher).toHaveBeenCalledTimes(2)
  expect(fetcher.mock.calls.every(([, init]) => !init.method || init.method === 'GET')).toBe(true)
})

it('HU-14: la fila consultada mantiene código, prioridad y enlaces reales', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({ ...identity, ...projection })))
  render(<MemoryRouter><AnalysisLookup /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Código del análisis'), { target: { value: identity.analysis_code } })
  fireEvent.click(screen.getByRole('button', { name: 'Consultar código' }))
  expect(await screen.findByRole('table')).toHaveAccessibleName('Resultado de consulta individual por código')
  expect(screen.getAllByRole('row')).toHaveLength(2)
  expect(screen.getByTestId('recommended-priority')).toHaveTextContent('Alta')
  expect(screen.getByRole('link', { name: 'Abrir detalle del análisis' })).toHaveAttribute('href','/contenidos/content14')
  expect(screen.getByRole('link', { name: 'Ver resultado del análisis' })).toHaveAttribute('href','/resultado?analisis=case14')
})

it('HU-14: recarga de Bandeja recupera el código de URL y consulta API', async () => {
  const fetcher = vi.fn().mockResolvedValue(response({ ...identity, ...projection }))
  vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter initialEntries={['/bandeja?codigo=' + identity.analysis_code]}><AnalysisLookup /></MemoryRouter>)
  expect(await screen.findByTestId('recommended-priority')).toHaveTextContent('Alta')
  expect(screen.getByLabelText('Código del análisis')).toHaveValue(identity.analysis_code)
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(1))
})

it('HU-14: editar el código retira la recomendación anterior y un 404 no la conserva', async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(response({ ...identity, ...projection })).mockResolvedValue(response({},404))
  vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><AnalysisLookup /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Código del análisis'), { target: { value: identity.analysis_code } })
  fireEvent.click(screen.getByRole('button', { name: 'Consultar código' }))
  await screen.findByTestId('recommended-priority')
  fireEvent.change(screen.getByLabelText('Código del análisis'), { target: { value: 'AN-999999999999' } })
  expect(screen.queryByTestId('recommended-priority')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Consultar código' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Análisis no disponible')
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})
