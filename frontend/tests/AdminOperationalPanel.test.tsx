import { render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import AdminOperationalPanel from '../src/AdminOperationalPanel'

it('HU-28/HU-29: presenta únicamente las métricas y eventos recibidos del backend', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => ({
    ok: true,
    status: 200,
    json: async () => url.endsWith('/users/metrics')
      ? { analyses: { total: 4, by_request_status: { PERSISTED: 3, FAILED: 1 }, by_inference_status: { COMPLETED: 3, FAILED: 1 } }, users: { total: 5, active: 4, inactive: 1, by_role: { ADMIN: 1, VERIFIER: 4 } } }
      : [{ id: 'evt-1', action: 'AUTH_LOGIN_SUCCEEDED', entity_type: 'auth', user_email: 'admin@example.invalid', created_at: '2026-11-13T20:00:00Z', details: {} }],
  })))
  render(<AdminOperationalPanel />)
  expect(await screen.findByText('Total de análisis: 4')).toBeInTheDocument()
  expect(screen.getByText('PERSISTED: 3')).toBeInTheDocument()
  expect(screen.getByText('AUTH_LOGIN_SUCCEEDED')).toBeInTheDocument()
  expect(screen.queryByText(/inventado|ejemplo/i)).not.toBeInTheDocument()
})

