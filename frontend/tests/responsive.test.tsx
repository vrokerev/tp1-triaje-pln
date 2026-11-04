import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import AppLayout from '../src/ui/AppLayout'
import PendingView, { pendingViews } from '../src/ui/PendingView'
import Confirmation from '../src/ui/Confirmation'
import type { Identity, Role } from '../src/auth-api'

// Datos de presentación exclusivamente unitarios; no acreditan identidad ni persistencia.
for (const view of Object.keys(pendingViews) as (keyof typeof pendingViews)[]) {
  it(`HU-06: ${view} identifica su alcance pendiente sin operaciones simuladas`, () => {
    render(<MemoryRouter><PendingView view={view} /></MemoryRouter>)
    expect(screen.getByText('Funcionalidad pendiente de implementación')).toBeInTheDocument()
    for (const button of screen.queryAllByRole('button')) expect(button).toBeDisabled()
    if (view === 'nuevo-analisis') expect(screen.getByLabelText('Contenido a analizar')).toBeDisabled()
    expect(screen.getByRole('link', { name: 'Volver a Inicio' })).toHaveAttribute('href', '/inicio')
  })
}

for (const role of ['VERIFIER', 'SUPERVISOR', 'ADMIN'] as Role[]) {
  it(`HU-06: navegación ${role} distingue vistas y operaciones restringidas`, () => {
    const user: Identity = { id: 'ui-test', email: 'ui@example.invalid', role, role_label: role, destination: '/inicio', is_demo: true }
    render(<MemoryRouter><AppLayout user={user} heading="Inicio"><p>Contenido unitario</p></AppLayout></MemoryRouter>)
    expect(screen.getByRole('navigation')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Bandeja Pendiente' })).toHaveAttribute('href', '/bandeja')
    expect(screen.queryByRole('link', { name: 'Administración' }) !== null).toBe(role === 'ADMIN')
    expect(screen.queryByRole('link', { name: 'Supervisión Pendiente' }) !== null).toBe(role === 'SUPERVISOR')
  })
}

it('HU-06: confirmación tiene descripción accesible y permite cancelar', () => {
  const cancel = vi.fn()
  render(<Confirmation title="Confirmación de prueba" busy={false} confirmLabel="Aplicar" onConfirm={vi.fn()} onCancel={cancel}><p>Descripción de la operación</p></Confirmation>)
  expect(screen.getByRole('alertdialog')).toHaveAccessibleDescription('Descripción de la operación')
  fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }))
  expect(cancel).toHaveBeenCalledOnce()
})

it('HU-06: no permite cancelar ni repetir una confirmación que está guardando', () => {
  render(<Confirmation title="Guardando" busy confirmLabel="Aplicar" onConfirm={vi.fn()} onCancel={vi.fn()}><p>Operación de prueba</p></Confirmation>)
  expect(screen.getByRole('button', { name: 'Cancelar' })).toBeDisabled()
  expect(screen.getByRole('button', { name: 'Guardando…' })).toBeDisabled()
})
