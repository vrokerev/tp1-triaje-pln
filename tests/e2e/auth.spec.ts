import { test, expect } from '../../frontend/node_modules/@playwright/test'

const base = process.env.AUTH_E2E_BASE_URL!
const credentials: Record<string, { email: string; password: string }> = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
const roles = [
  { key: 'VERIFIER', label: 'Verificador', path: '/verificacion', denied: '/administracion' },
  { key: 'SUPERVISOR', label: 'Supervisor/Editor', path: '/supervision', denied: '/verificacion' },
  { key: 'ADMIN', label: 'Administrador', path: '/administracion', denied: '/supervision' },
]

test('HU-03: obligatorios, URL protegida y error genérico con servicios reales', async ({ page }) => {
  await page.goto(base + '/administracion')
  await expect(page.getByRole('button', { name: 'Ingresar' })).toBeVisible()
  await expect(page).toHaveURL(base + '/ingresar')
  await page.getByRole('button', { name: 'Ingresar' }).click()
  await expect(page.getByText('El correo es obligatorio')).toBeVisible()
  await expect(page.getByText('La contraseña es obligatoria')).toBeVisible()
  const user = credentials.VERIFIER
  await page.getByLabel('Correo electrónico').fill(user.email)
  await page.getByLabel('Contraseña').fill('incorrect-e2e-password')
  await page.getByRole('button', { name: 'Ingresar' }).click()
  await expect(page.getByRole('alert')).toHaveText('Correo o contraseña incorrectos')
  await page.getByLabel('Correo electrónico').fill('missing@tp1.invalid')
  await page.getByLabel('Contraseña').fill('incorrect-e2e-password')
  await page.getByRole('button', { name: 'Ingresar' }).click()
  await expect(page.getByRole('alert')).toHaveText('Correo o contraseña incorrectos')
  await page.getByLabel('Contraseña').fill('')
  await page.screenshot({ path: `docs/evidencias/hu03-login-${page.viewportSize()!.width}.png`, fullPage: true })
})

for (const role of roles) {
  test(`HU-03: login, recarga, permisos y logout real ${role.label}`, async ({ page, context }) => {
    const errors: string[] = []
    page.on('pageerror', error => errors.push(error.message))
    await page.goto(base + '/ingresar')
    await page.getByLabel('Correo electrónico').fill(credentials[role.key].email)
    await page.getByLabel('Contraseña').fill(credentials[role.key].password)
    await page.getByRole('button', { name: 'Ingresar' }).click()
    await expect(page).toHaveURL(base + role.path)
    await expect(page.getByRole('heading', { name: `Área de ${role.label}`, exact: true })).toBeVisible()
    await page.reload()
    await expect(page.getByText('Sesión iniciada correctamente.')).toBeVisible()
    expect(await page.evaluate(() => localStorage.length + sessionStorage.length)).toBe(0)
    expect(await page.evaluate(() => document.cookie.includes('tp1_session'))).toBe(false)
    const cookie = (await context.cookies()).find(c => c.name === 'tp1_session')!
    expect(cookie.httpOnly).toBe(true)
    expect(cookie.sameSite).toBe('Strict')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    await page.screenshot({ path: `docs/evidencias/hu03-${role.key.toLowerCase()}-${page.viewportSize()!.width}.png`, fullPage: true })
    await page.goto(base + role.denied)
    await expect(page.getByRole('heading', { name: 'Acceso no autorizado' })).toBeVisible()
    await page.getByRole('link', { name: 'Volver a mi área' }).click()
    await expect(page.getByText('Sesión iniciada correctamente.')).toBeVisible()
    await page.getByRole('button', { name: 'Cerrar sesión' }).click()
    await expect(page.getByRole('button', { name: 'Ingresar' })).toBeVisible()
    await page.goto(base + role.path)
    await expect(page.getByRole('button', { name: 'Ingresar' })).toBeVisible()
    expect(errors).toEqual([])
  })
}
