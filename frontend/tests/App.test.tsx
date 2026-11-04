import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import App from '../src/Foundation'

// Dobles solo para comportamiento de UI. La conexión real se prueba en tests/e2e.
describe('HU-01: estado real solicitado a API', () => {
  it('muestra conectado cuando ambas respuestas son válidas', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: 'ok' }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: 'ready' }) }))
    render(<App />)
    expect(await screen.findByText('Entorno conectado')).toBeInTheDocument()
    expect(fetch).toHaveBeenCalledTimes(2)
  })
  it('no inventa éxito si la API no responde', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('network')))
    render(<App />)
    expect(await screen.findByText('Backend no disponible')).toBeInTheDocument()
    expect(screen.queryByText('Entorno conectado')).not.toBeInTheDocument()
  })
  it('distingue BD caída de API viva', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: 'ok' }) })
      .mockResolvedValueOnce({ ok: false }))
    render(<App />)
    expect(await screen.findByText('Base de datos no disponible')).toBeInTheDocument()
  })
})
