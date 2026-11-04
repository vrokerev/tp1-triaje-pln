import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import Administration from '../src/Administration'

// Dobles HTTP: solo estados e interacciones. La persistencia se verifica con PostgreSQL/E2E.
const user = { id: 'target-id', email: 'ui@example.invalid', role: 'VERIFIER', role_label: 'Verificador', is_active: true, is_demo: true }
function setup(patchStatus = 200) {
  const callback = vi.fn().mockResolvedValue(undefined)
  const fetcher = vi.fn(async (url: string, options?: RequestInit) => {
    if (url.endsWith('/users/supervision')) return { ok: true, status: 200, json: async () => ({ verifiers: [], supervisors: [] }) }
    if (options?.method === 'PATCH') return { ok: patchStatus === 200, status: patchStatus, json: async () => patchStatus === 200 ? { user: { ...user, role: 'SUPERVISOR' }, changed: true } : { detail: 'El rol cambió desde su consulta. Actualice la lista.' } }
    return { ok: true, status: 200, json: async () => url.endsWith('/role-history') ? [] : [user] }
  })
  vi.stubGlobal('fetch', fetcher)
  render(<Administration onPermissionChange={callback} />)
  return { fetcher, callback }
}

it('HU-04 CA01: lista usuarios reales recibidos y desactiva guardar sin cambios', async () => {
  setup()
  expect(await screen.findByText(user.email)).toBeInTheDocument()
  expect(screen.getByText('Activa')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: `Guardar rol de ${user.email}` })).toBeDisabled()
  expect(screen.getByText('No hay cambios de roles registrados.')).toBeInTheDocument()
})

it('HU-04 CA02: permite cancelar antes de enviar el cambio', async () => {
  const { fetcher } = setup()
  await screen.findByText(user.email)
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 'SUPERVISOR' } })
  fireEvent.click(screen.getByRole('button', { name: `Guardar rol de ${user.email}` }))
  expect(screen.getByRole('alertdialog')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }))
  expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument()
  expect(fetcher.mock.calls.filter(call => call[1]?.method === 'PATCH')).toHaveLength(0)
})

it('HU-04 CA02: confirmación, petición única y aviso de éxito', async () => {
  const { fetcher, callback } = setup()
  await screen.findByText(user.email)
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 'SUPERVISOR' } })
  fireEvent.click(screen.getByRole('button', { name: `Guardar rol de ${user.email}` }))
  const confirm = screen.getByRole('button', { name: 'Confirmar cambio' })
  fireEvent.click(confirm)
  fireEvent.click(confirm)
  expect(await screen.findByText(`Rol actualizado para ${user.email}.`)).toBeInTheDocument()
  await waitFor(() => expect(callback).toHaveBeenCalledOnce())
  const calls = fetcher.mock.calls.filter(call => call[1]?.method === 'PATCH')
  expect(calls).toHaveLength(1)
  expect(JSON.parse(calls[0][1]!.body as string)).toEqual({ role: 'SUPERVISOR', expected_role: 'VERIFIER' })
})

it('HU-04: muestra conflicto claro sin anunciar éxito', async () => {
  setup(409)
  await screen.findByText(user.email)
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 'ADMIN' } })
  fireEvent.click(screen.getByRole('button', { name: `Guardar rol de ${user.email}` }))
  fireEvent.click(screen.getByRole('button', { name: 'Confirmar cambio' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('El rol cambió desde su consulta.')
  expect(screen.queryByText(/Rol actualizado/)).not.toBeInTheDocument()
})

it('HU-04 CA05: limpia datos y revalida identidad al perder autorización', async () => {
  const callback = vi.fn().mockResolvedValue(undefined)
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 403 }))
  render(<Administration onPermissionChange={callback} />)
  expect((await screen.findAllByRole('alert')).every(alert => alert.textContent?.includes('No tiene permiso'))).toBe(true)
  await waitFor(() => expect(callback).toHaveBeenCalled())
  expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
})
