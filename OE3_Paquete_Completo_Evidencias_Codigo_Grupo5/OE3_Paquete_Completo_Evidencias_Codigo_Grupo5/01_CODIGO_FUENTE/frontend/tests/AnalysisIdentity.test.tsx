import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import AnalysisIdentity, { formatAnalysisTime } from '../src/AnalysisIdentity'
import AnalysisLookup from '../src/AnalysisLookup'
import TextRegistration from '../src/TextRegistration'
import UrlRegistration from '../src/UrlRegistration'
import FileRegistration from '../src/FileRegistration'
import ContentDetail from '../src/ContentDetail'

// HTTP doubles verify UI only; PostgreSQL sequence/time/concurrency use integration/E2E.
const record = { content_id: 'content-test', analysis_id: 'case-test', created_by: 'user-test', raw_text: 'Texto ficticio HU-11.', created_at: '2020-01-01T12:00:00Z', analysis_code: 'AN-000000000123', analysis_created_at: '2026-01-01T02:30:00Z', analysis_status: 'RECEIVED', content_type: 'TEXT' }
const response = (data: unknown, status = 200) => ({ ok: status < 400, status, json: async () => data })

it('HU-11: fecha de Perú cambia al día anterior respecto de UTC', () => {
  const formatted = formatAnalysisTime('2026-01-01T02:30:00Z')
  expect(formatted).toMatch(/31.*dic.*2025/)
  expect(formatted).toContain('21:30:00')
})

it('HU-11: identifica código/timestamp del servidor, estado y zona explícitos', () => {
  render(<AnalysisIdentity record={record} />)
  expect(screen.getByTestId('analysis-code')).toHaveTextContent(record.analysis_code)
  expect(screen.getByTestId('analysis-created-at')).toHaveAttribute('dateTime', record.analysis_created_at)
  expect(screen.getByText(/hora de Perú/)).toBeInTheDocument()
  expect(screen.getByText('RECEIVED', { exact: true })).toBeInTheDocument()
})

it('HU-11: respuesta incompleta no fabrica un código o fecha', () => {
  render(<AnalysisIdentity record={{ analysis_status: 'PENDING' }} />)
  expect(screen.getByText('Identificación no disponible')).toBeInTheDocument()
  expect(screen.getByText('Fecha no disponible')).toBeInTheDocument()
  expect(screen.queryByTestId('analysis-created-at')).not.toBeInTheDocument()
})

it.each(['', 'an-000000000123', 'not-a-code', 'AN-123'])('HU-11 CA03: formato inválido de consulta no se envía (%#)', async code => {
  const fetcher = vi.fn(); vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><AnalysisLookup /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Código del análisis'), { target: { value: code } })
  fireEvent.click(screen.getByRole('button', { name: 'Consultar código' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('12 dígitos')
  expect(fetcher).not.toHaveBeenCalled()
})

it('HU-11: consulta privada presenta identidad recuperada y enlace al detalle', async () => {
  const fetcher = vi.fn().mockResolvedValue(response(record)); vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><AnalysisLookup /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Código del análisis'), { target: { value: record.analysis_code } })
  fireEvent.click(screen.getByRole('button', { name: 'Consultar código' }))
  expect(await screen.findByTestId('analysis-code')).toHaveTextContent(record.analysis_code)
  expect(screen.getByRole('link', { name: 'Abrir detalle del análisis' })).toHaveAttribute('href', '/contenidos/content-test')
  expect(fetcher.mock.calls[0][0]).toContain('/analyses/by-code/' + record.analysis_code)
  expect(fetcher.mock.calls[0][1]).toMatchObject({ credentials: 'include', cache: 'no-store' })
})

it.each([[404, 'Análisis no disponible'], [401, 'sesión venció'], [403, 'rol Verificador']])('HU-11: consulta %i no revela datos privados', async (status, message) => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({}, status as number)))
  render(<MemoryRouter><AnalysisLookup /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Código del análisis'), { target: { value: record.analysis_code } })
  fireEvent.click(screen.getByRole('button', { name: 'Consultar código' }))
  expect(await screen.findByRole('alert')).toHaveTextContent(message as string)
  expect(screen.queryByTestId('analysis-code')).not.toBeInTheDocument()
})

it('HU-11: fallo de red conserva código y reintento/doble clic no duplica consulta activa', async () => {
  const fetcher = vi.fn().mockRejectedValueOnce(new TypeError('network')).mockResolvedValueOnce(response(record)); vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><AnalysisLookup /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Código del análisis'), { target: { value: record.analysis_code } })
  const send = screen.getByRole('button', { name: 'Consultar código' })
  fireEvent.click(send); fireEvent.click(send); await screen.findByRole('alert')
  expect(screen.getByLabelText('Código del análisis')).toHaveValue(record.analysis_code)
  fireEvent.click(send); await screen.findByTestId('analysis-code')
  expect(fetcher).toHaveBeenCalledTimes(2)
})

it.each(['text', 'url', 'file'])('HU-11: confirmación %s muestra identidad recibida sin enviarla como entrada', async mode => {
  const fetcher = vi.fn()
  if (mode === 'file') fetcher.mockResolvedValueOnce(response({ max_bytes: 100000, extensions: ['.pdf'] }))
  fetcher.mockResolvedValue(response(record, 201)); vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter>{mode === 'text' ? <TextRegistration /> : mode === 'url' ? <UrlRegistration /> : <FileRegistration />}</MemoryRouter>)
  if (mode === 'text') {
    fireEvent.change(screen.getByLabelText('Contenido textual *'), { target: { value: record.raw_text } })
    fireEvent.click(screen.getByRole('button', { name: 'Registrar contenido' }))
  } else if (mode === 'url') {
    fireEvent.change(screen.getByLabelText('URL de la fuente *'), { target: { value: 'https://example.org/source' } })
    fireEvent.change(screen.getByLabelText('Texto asociado *'), { target: { value: record.raw_text } })
    fireEvent.click(screen.getByRole('button', { name: 'Registrar enlace' }))
  } else {
    await screen.findByText(/Máximo/)
    fireEvent.change(screen.getByLabelText('Archivo o imagen *'), { target: { files: [new File(['test fixture'], 'prueba.pdf')] } })
    fireEvent.click(screen.getByRole('button', { name: 'Adjuntar y registrar caso' }))
  }
  expect(await screen.findByTestId('analysis-code')).toHaveTextContent(record.analysis_code)
  const body = fetcher.mock.calls.at(-1)![1].body
  if (mode === 'file') expect((body as FormData).has('analysis_code')).toBe(false)
  else expect(JSON.parse(body)).not.toHaveProperty('analysis_code')
})

it.each([false, true])('HU-11: detalle/procesamiento muestra fecha de análisis independiente de contenido (%s)', async processing => {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(response(record))
    .mockResolvedValueOnce(response({ items: [] }))
    .mockResolvedValueOnce(response({ items: [] })))
  render(<MemoryRouter><ContentDetail contentId={record.content_id} processing={processing} /></MemoryRouter>)
  expect(await screen.findByTestId('analysis-code')).toHaveTextContent(record.analysis_code)
  expect(screen.getByTestId('analysis-created-at')).toHaveAttribute('dateTime', record.analysis_created_at)
  expect(screen.getByText('Fecha y hora de registro del contenido')).toBeInTheDocument()
  expect(screen.getAllByText('RECEIVED', { exact: true })).toHaveLength(1)
})
