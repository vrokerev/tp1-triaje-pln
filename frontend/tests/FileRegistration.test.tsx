import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import FileRegistration from '../src/FileRegistration'

// HTTP doubles for UI only. Real PG/Azurite/parser proof is integration + Chromium.
const options = { max_bytes: 1024, extensions: ['.pdf', '.docx', '.jpg', '.jpeg', '.png'] }
const record = { content_id: 'file-test', analysis_id: 'case-test', original_filename: 'prueba.pdf', content_type: 'FILE', extracted_text: 'Texto ficticio recuperado.', extraction_status: 'READY', extraction_message: 'Texto recuperado.', analysis_status: 'PENDING' }
function response(value: unknown, status = 200) { return { ok: status < 400, status, json: async () => value } }
async function mount(fetcher: ReturnType<typeof vi.fn>) {
  vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter><FileRegistration /></MemoryRouter>)
  await waitFor(() => expect(screen.getByLabelText('Archivo o imagen *')).toBeEnabled())
}
function select(file: File) { fireEvent.change(screen.getByLabelText('Archivo o imagen *'), { target: { files: [file] } }) }

it.each([['empty.pdf', '', 'vacío'], ['no.txt', 'text', 'Tipos permitidos'], ['large.pdf', 'x'.repeat(1025), 'tamaño máximo']])('HU-09 CA01/05: %s se rechaza en UI', async (name, content, error) => {
  const fetcher = vi.fn().mockResolvedValue(response(options)); await mount(fetcher)
  select(new File([content], name))
  fireEvent.click(screen.getByRole('button', { name: 'Adjuntar y registrar caso' }))
  expect(await screen.findByRole('alert')).toHaveTextContent(error)
  expect(fetcher).toHaveBeenCalledOnce()
})

it('HU-09: archivo obligatorio antes de enviar', async () => {
  const fetcher = vi.fn().mockResolvedValue(response(options)); await mount(fetcher)
  fireEvent.click(screen.getByRole('button', { name: 'Adjuntar y registrar caso' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Seleccione un archivo')
  expect(fetcher).toHaveBeenCalledOnce()
})

it('HU-09: multipart real, evita doble clic y confirma únicamente después de respuesta', async () => {
  let finish!: (value: unknown) => void
  const fetcher = vi.fn().mockResolvedValueOnce(response(options)).mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
  await mount(fetcher); select(new File(['%PDF-fixture'], 'prueba.pdf', { type: 'application/pdf' }))
  const send = screen.getByRole('button', { name: 'Adjuntar y registrar caso' })
  fireEvent.click(send); fireEvent.click(send)
  expect(send).toBeDisabled()
  expect(screen.queryByText(/Archivo registrado correctamente/)).not.toBeInTheDocument()
  const request = fetcher.mock.calls[1][1]
  expect(request.body).toBeInstanceOf(FormData)
  expect(request.headers).not.toHaveProperty('Content-Type')
  finish(response(record, 201))
  expect(await screen.findByTestId('file-extracted-text')).toHaveTextContent(record.extracted_text)
  expect(screen.getByRole('link', { name: 'Abrir adjunto registrado' })).toHaveAttribute('href', '/contenidos/file-test')
  expect(fetcher).toHaveBeenCalledTimes(2)
})

it('HU-09: fallo de red preserva selección y clave para reintentar', async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(response(options)).mockRejectedValueOnce(new TypeError('network')).mockResolvedValueOnce(response(record, 201))
  await mount(fetcher); select(new File(['%PDF-fixture'], 'prueba.pdf'))
  const send = screen.getByRole('button', { name: 'Adjuntar y registrar caso' })
  fireEvent.click(send); await screen.findByRole('alert')
  expect(screen.getByText('prueba.pdf')).toBeInTheDocument()
  fireEvent.click(send); await screen.findByText(/Archivo registrado correctamente/)
  expect(fetcher.mock.calls[1][1].body.get('idempotency_key')).toBe(fetcher.mock.calls[2][1].body.get('idempotency_key'))
})

it.each(['NO_TEXT', 'FAILED'])('HU-09 CA04: %s conserva referencia sin inventar texto', async status => {
  const fetcher = vi.fn().mockResolvedValueOnce(response(options)).mockResolvedValueOnce(response({ ...record, extracted_text: null, extraction_status: status, extraction_message: 'Estado real de prueba.' }, 201))
  await mount(fetcher); select(new File(['%PDF-fixture'], 'prueba.pdf'))
  fireEvent.click(screen.getByRole('button', { name: 'Adjuntar y registrar caso' }))
  await screen.findByText(/Archivo registrado correctamente/)
  expect(screen.queryByTestId('file-extracted-text')).not.toBeInTheDocument()
  expect(screen.getByText(/No se inventaron contenido/)).toBeInTheDocument()
})

it('HU-09: muestra rechazo seguro de formato del backend', async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(response(options)).mockResolvedValueOnce(response({ detail: 'La firma no corresponde a PDF.' }, 422))
  await mount(fetcher); select(new File(['false binary'], 'prueba.pdf'))
  fireEvent.click(screen.getByRole('button', { name: 'Adjuntar y registrar caso' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('La firma no corresponde a PDF.')
  expect(screen.getByText('prueba.pdf')).toBeInTheDocument()
})
