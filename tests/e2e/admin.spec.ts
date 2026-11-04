import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'

const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
const origin = { Origin: base }

async function login(page: Page, role: string) {
  await page.goto(base + '/ingresar')
  await page.getByLabel('Correo electrónico').fill(credentials[role].email)
  await page.getByLabel('Contraseña').fill(credentials[role].password)
  await page.getByRole('button', { name: 'Ingresar' }).click()
  await expect(page.getByText('Sesión iniciada correctamente.')).toBeVisible()
}

test('HU-04 CA01/02/04 E1: cambio real, auditoría, permisos de sesión y restauración', async ({ page, browser }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  const userContext = await browser.newContext()
  const userPage = await userContext.newPage()
  try {
    await login(userPage, 'VERIFIER')
    await login(page, 'ADMIN')
    await expect(page.getByRole('heading', { name: 'Usuarios y roles' })).toBeVisible()
    const email = credentials.VERIFIER.email
    const select = page.getByRole('combobox', { name: `Nuevo rol para ${email}` })
    const save = page.getByRole('button', { name: `Guardar rol de ${email}` })
    await expect(select).toHaveValue('VERIFIER')
    await select.selectOption('SUPERVISOR')
    await save.click()
    await expect(page.getByRole('alertdialog')).toBeVisible()
    await page.getByRole('button', { name: 'Cancelar', exact: true }).click()
    await expect(page.getByRole('alertdialog')).toHaveCount(0)
    await save.click()
    await page.getByRole('button', { name: 'Confirmar cambio', exact: true }).click()
    await expect(page.getByRole('status').filter({ hasText: 'Rol actualizado' })).toBeVisible()
    await expect(select).toHaveValue('SUPERVISOR')
    const denied = await userContext.request.get(api + '/access/VERIFIER')
    const allowed = await userContext.request.get(api + '/access/SUPERVISOR')
    expect(denied.status()).toBe(403)
    expect(allowed.status()).toBe(200)
    await userPage.reload()
    await expect(userPage.getByRole('heading', { name: 'Acceso no autorizado' })).toBeVisible()
    await userPage.getByRole('link', { name: 'Volver a mi área' }).click()
    await expect(userPage).toHaveURL(base + '/supervision')
    await page.reload()
    await expect(select).toHaveValue('SUPERVISOR')
    const history = await page.context().request.get(api + '/users/role-history')
    const events = await history.json()
    expect(events.some((event: { user_email: string; old_role: string; new_role: string; actor_email: string }) => event.user_email === email && event.old_role === 'VERIFIER' && event.new_role === 'SUPERVISOR' && event.actor_email === credentials.ADMIN.email)).toBe(true)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.screenshot({ path: `docs/evidencias/hu04-admin-${page.viewportSize()!.width}.png`, fullPage: true })
    await select.selectOption('VERIFIER')
    await save.click()
    const restored = page.waitForResponse(response => response.request().method() === 'PATCH' && response.url().includes('/role'))
    await page.getByRole('button', { name: 'Confirmar cambio', exact: true }).click()
    expect((await restored).status()).toBe(200)
    await expect(select).toHaveValue('VERIFIER')
    expect((await userContext.request.get(api + '/access/VERIFIER')).status()).toBe(200)
    expect(errors).toEqual([])
  } finally { await userContext.close() }
})

test('HU-04 CA03/05 E2: verificador y supervisor reciben rechazo real', async ({ page }) => {
  for (const role of ['VERIFIER', 'SUPERVISOR']) {
    await login(page, role)
    expect((await page.context().request.get(api + '/users')).status()).toBe(403)
    expect((await page.context().request.get(api + '/users/role-history')).status()).toBe(403)
    const me = await (await page.context().request.get(api + '/auth/me')).json()
    expect((await page.context().request.patch(api + `/users/${me.id}/role`, { headers: origin, data: { role: 'ADMIN' } })).status()).toBe(403)
    await page.goto(base + '/administracion')
    await expect(page.getByRole('heading', { name: 'Acceso no autorizado' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Usuarios y roles' })).toHaveCount(0)
    await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
    await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  }
})

test('HU-04 E3 y protección complementaria del último administrador', async ({ page }) => {
  await login(page, 'ADMIN')
  const users = await (await page.context().request.get(api + '/users')).json()
  const verifier = users.find((user: { email: string }) => user.email === credentials.VERIFIER.email)
  const invalid = await page.context().request.patch(api + `/users/${verifier.id}/role`, { headers: origin, data: { role: 'ROOT' } })
  expect(invalid.status()).toBe(422)
  await page.getByRole('combobox', { name: `Nuevo rol para ${credentials.ADMIN.email}` }).selectOption('VERIFIER')
  await page.getByRole('button', { name: `Guardar rol de ${credentials.ADMIN.email}` }).click()
  await page.getByRole('button', { name: 'Confirmar cambio', exact: true }).click()
  await expect(page.getByRole('alert')).toHaveText('Debe conservar al menos un administrador activo')
  await page.getByRole('button', { name: 'Actualizar lista' }).click()
  await expect(page.getByRole('combobox', { name: `Nuevo rol para ${credentials.ADMIN.email}` })).toHaveValue('ADMIN')
})
