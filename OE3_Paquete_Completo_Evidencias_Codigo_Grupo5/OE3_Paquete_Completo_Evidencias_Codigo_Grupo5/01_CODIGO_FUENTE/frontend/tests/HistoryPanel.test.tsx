import { render, screen, within } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import HistoryPanel from '../src/HistoryPanel'

it('HU-25: muestra eventos automáticos y humanos en orden visual', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({ items: [
    { reference_id: 'a', event_type: 'SYSTEM', action: 'ANALYSIS_CREATED', source: 'SYSTEM', created_at: '2026-11-13T10:00:00Z' },
    { reference_id: 'f', event_type: 'FEEDBACK', action: 'COMMENT', source: 'HU-24', actor_email: 'verifier@example.invalid', created_at: '2026-11-13T10:01:00Z', details: { comment: 'Comentario trazable' } },
  ] }) }))
  render(<HistoryPanel analysisId="a1" />)
  expect(await screen.findByText('Automático')).toBeInTheDocument()
  expect(within(screen.getAllByRole('listitem')[0]).getByText(/ANALYSIS_CREATED/)).toBeInTheDocument()
  expect(screen.getByText('Feedback')).toBeInTheDocument()
  expect(within(screen.getAllByRole('listitem')[1]).getByText(/COMMENT/)).toBeInTheDocument()
  expect(screen.getByText('Comentario trazable')).toBeInTheDocument()
})
