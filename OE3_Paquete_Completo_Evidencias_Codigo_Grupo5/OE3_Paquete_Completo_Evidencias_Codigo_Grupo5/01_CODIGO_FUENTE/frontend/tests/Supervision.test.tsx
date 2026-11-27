import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import Supervision from '../src/Supervision'

// Dobles HTTP exclusivamente para interacción/estados, no acreditan persistencia.
const verifier = { id: 'v-id', email: 'v@example.invalid', is_demo: true, is_active: true, supervisor_id: null, supervisor_email: null }
const supervisors = [{ id: 's1', email: 's1@example.invalid', is_demo: true, is_active: true }, { id: 's2', email: 's2@example.invalid', is_demo: true, is_active: true }]
function setup(status = 200, options = supervisors, detail = 'La relación cambió desde su consulta.') {
  const saved = vi.fn().mockResolvedValue(undefined)
  const permission = vi.fn().mockResolvedValue(undefined)
  const fetcher = vi.fn(async (_url: string, init?: RequestInit) => init?.method === 'PATCH' ? {
    ok: status === 200, status, json: async () => status === 200 ? { changed: true, verifier } : { detail },
  } : { ok: true, status: 200, json: async () => ({ verifiers: [verifier], supervisors: options }) })
  vi.stubGlobal('fetch', fetcher)
  render(<Supervision revision={0} onSaved={saved} onPermissionChange={permission} />)
  return { fetcher, saved, permission }
}

it('HU-05 CA01/02: distingue sin supervisor y ofrece únicamente los candidatos del backend', async () => {
  setup()
  await screen.findByText('Sin supervisor')
  const select = screen.getByRole('combobox')
  expect(select.children).toHaveLength(3)
  expect(screen.getByRole('button', { name: `Guardar supervisor de ${verifier.email}` })).toBeDisabled()
})

it('HU-05: no permite guardar cuando no hay supervisores disponibles', async () => {
  setup(200, [])
  await screen.findByText(/No hay usuarios con rol/)
  expect(screen.getByRole('combobox')).toBeDisabled()
  expect(screen.getByRole('button', { name: `Guardar supervisor de ${verifier.email}` })).toBeDisabled()
})

it('HU-05: cancelar no envía PATCH', async () => {
  const { fetcher } = setup()
  await screen.findByText('Sin supervisor')
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 's1' } })
  fireEvent.click(screen.getByRole('button', { name: `Guardar supervisor de ${verifier.email}` }))
  expect(screen.getByRole('alertdialog')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Cancelar asignación' }))
  expect(fetcher.mock.calls.filter(call => call[1]?.method === 'PATCH')).toHaveLength(0)
})

it('HU-05 E1: confirma y evita solicitudes de escritura duplicadas', async () => {
  const { fetcher, saved } = setup()
  await screen.findByText('Sin supervisor')
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 's2' } })
  fireEvent.click(screen.getByRole('button', { name: `Guardar supervisor de ${verifier.email}` }))
  const confirm = screen.getByRole('button', { name: 'Confirmar asignación' })
  fireEvent.click(confirm)
  fireEvent.click(confirm)
  expect(await screen.findByText(`Supervisor actualizado para ${verifier.email}.`)).toBeInTheDocument()
  await waitFor(() => expect(saved).toHaveBeenCalledOnce())
  const calls = fetcher.mock.calls.filter(call => call[1]?.method === 'PATCH')
  expect(calls).toHaveLength(1)
  expect(JSON.parse(calls[0][1]!.body as string)).toEqual({ supervisor_id: 's2', expected_supervisor_id: null })
})

it('HU-05/06: comunica un conflicto largo completo y permite actualizar', async () => {
  const detail = 'La relación cambió desde su consulta. ' + 'Información adicional de presentación. '.repeat(4)
  setup(409, supervisors, detail)
  await screen.findByText('Sin supervisor')
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 's1' } })
  fireEvent.click(screen.getByRole('button', { name: `Guardar supervisor de ${verifier.email}` }))
  fireEvent.click(screen.getByRole('button', { name: 'Confirmar asignación' }))
  expect(await screen.findByRole('alert')).toHaveTextContent(detail.trim())
  expect(screen.getByRole('button', { name: 'Actualizar jerarquía' })).toBeEnabled()
})

it('HU-05 CA05: retira la jerarquía y revalida sesión ante un 403', async () => {
  const permission = vi.fn().mockResolvedValue(undefined)
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 403 }))
  render(<Supervision revision={0} onSaved={vi.fn()} onPermissionChange={permission} />)
  await screen.findByRole('alert')
  await waitFor(() => expect(permission).toHaveBeenCalled())
  expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
})
