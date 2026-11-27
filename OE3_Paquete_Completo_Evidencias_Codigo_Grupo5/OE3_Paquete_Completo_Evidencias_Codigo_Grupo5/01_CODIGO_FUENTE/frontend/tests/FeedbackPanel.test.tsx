import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import FeedbackPanel from '../src/FeedbackPanel'

const response = (data: unknown, status = 200) => ({ ok: status < 400, status, json: async () => data })

it('HU-24: muestra comentarios y respuestas en su relación persistida', async () => {
  const fetcher = vi.fn().mockResolvedValue(response({ items: [{ id: 'f1', author_id: 'u1', created_at: '2026-11-13T20:00:00Z', comment: 'Comentario original', responses: [{ id: 'r1', author_id: 's1', created_at: '2026-11-13T20:01:00Z', response: 'Respuesta del supervisor' }] }] }))
  vi.stubGlobal('fetch', fetcher)
  render(<FeedbackPanel analysisId="a1" />)
  expect(await screen.findByText('Comentario original')).toBeInTheDocument()
  expect(screen.getByText('Respuesta del supervisor')).toBeInTheDocument()
  expect(screen.getByText('Nuevo comentario')).toBeInTheDocument()
})

it('HU-24: conserva historial y muestra estado vacío sin inventar comentarios', async () => {
  const fetcher = vi.fn().mockResolvedValue(response({ items: [] }))
  vi.stubGlobal('fetch', fetcher)
  render(<FeedbackPanel analysisId="a2" />)
  expect(await screen.findByText('No hay comentarios registrados.')).toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('Nuevo comentario'), { target: { value: 'Nuevo' } })
  fireEvent.click(screen.getByRole('button', { name: 'Agregar comentario' }))
  await waitFor(() => expect(fetcher).toHaveBeenCalledWith(expect.stringContaining('/analyses/a2/feedback'), expect.objectContaining({ method: 'POST' })))
})
