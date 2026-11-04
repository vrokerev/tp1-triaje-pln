import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, it, vi } from 'vitest'
import App from '../src/App'

beforeEach(() => { window.history.replaceState({}, '', '/ingresar') })

// Dobles HTTP solo para interacción/errores de UI; la autenticación real se prueba en E2E.
it('HU-03 CA01: exige correo y contraseña antes de enviar', async () => {
  const fetcher = vi.fn().mockResolvedValue({ ok: false, status: 401 })
  vi.stubGlobal('fetch', fetcher)
  render(<App />)
  const submit = await screen.findByRole('button', { name: 'Ingresar' })
  fireEvent.click(submit)
  expect(await screen.findByText('El correo es obligatorio')).toBeInTheDocument()
  expect(screen.getByText('La contraseña es obligatoria')).toBeInTheDocument()
  expect(screen.getByLabelText('Correo electrónico *')).toBeRequired()
  expect(screen.getByLabelText('Contraseña *')).toHaveAttribute('type', 'password')
  expect(fetcher).toHaveBeenCalledTimes(1) // solo me, ningún login vacío
})

it('HU-03 CA03: error genérico y contraseña vaciada tras rechazo', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 401 }))
  render(<App />)
  await screen.findByRole('button', { name: 'Ingresar' })
  fireEvent.change(screen.getByLabelText('Correo electrónico *'), { target: { value: 'test@example.invalid' } })
  fireEvent.change(screen.getByLabelText('Contraseña *'), { target: { value: 'test-ui-only' } })
  fireEvent.click(screen.getByRole('button', { name: 'Ingresar' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Correo o contraseña incorrectos')
  expect(screen.getByLabelText('Contraseña *')).toHaveValue('')
})

it('HU-03 CA04: URL directa protegida redirige al inicio sin sesión', async () => {
  window.history.replaceState({}, '', '/administracion')
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 401 }))
  render(<App />)
  await screen.findByRole('button', { name: 'Ingresar' })
  await waitFor(() => expect(window.location.pathname).toBe('/ingresar'))
  expect(screen.queryByText('Sesión iniciada correctamente.')).not.toBeInTheDocument()
})
