import { render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import SupervisionPanel from '../src/SupervisionPanel'

it('HU-27: muestra categorías y contadores recibidos del backend', async () => {
  const fetcher = vi.fn()
    .mockResolvedValueOnce({ ok: true, status: 200, json: async () => ({ verifiers: [{ id: 'v1', email: 'v@example.invalid', is_active: true }], items: [] }) })
    .mockResolvedValueOnce({ ok: true, status: 200, json: async () => ({ counts: { UNASSIGNED: 2, IN_REVIEW: 1, OBSERVED: 3 }, items: [] }) })
  vi.stubGlobal('fetch', fetcher)
  render(<SupervisionPanel />)
  expect(await screen.findByText('Sin asignar (2)')).toBeInTheDocument()
  expect(screen.getByText('En revisión (1)')).toBeInTheDocument()
  expect(screen.getByText('Observados (3)')).toBeInTheDocument()
})
