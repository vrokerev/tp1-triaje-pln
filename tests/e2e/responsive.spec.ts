import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'

const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
let lastLogin = 0
const views = [
  ['bandeja', 'Bandeja de análisis', 'Bandeja'],
  ['nuevo-analisis', 'Nuevo análisis', 'Nuevo análisis'],
  ['procesamiento', 'Procesamiento', 'Procesamiento Pendiente'],
  ['resultado', 'Resultado del análisis', 'Resultado Pendiente'],
  ['historial', 'Historial', 'Historial'],
]
async function login(page: Page, role: string) {
  // Respect the unchanged production limit (30 logins/IP/minute) across 36 role logins.
  const pause = Math.max(0, 2100 - (Date.now() - lastLogin))
  if (pause) await page.waitForTimeout(pause)
  lastLogin = Date.now()
  await page.goto(base + '/ingresar')
  await page.getByLabel('Correo electrónico').fill(credentials[role].email)
  await page.getByLabel('Contraseña').fill(credentials[role].password)
  await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
  await expect(page.getByText('Sesión iniciada correctamente.')).toBeVisible()
}
async function noOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
}
async function snapshot(page: Page, view: string) {
  await noOverflow(page)
  if ([390, 1280].includes(page.viewportSize()!.width)) await page.screenshot({ path: `docs/evidencias/hu06-${view}-${page.viewportSize()!.width}.png`, fullPage: true })
}
async function navigate(page: Page, name: string) {
  const toggle = page.getByRole('button', { name: 'Menú', exact: true })
  if (await toggle.isVisible()) {
    await toggle.click()
    await expect(page.getByRole('dialog', { name: 'Menú de navegación' })).toBeVisible()
  }
  await page.getByRole('navigation', { name: 'Navegación principal' }).getByRole('link', { name, exact: true }).click()
  await expect(page.getByRole('dialog', { name: 'Menú de navegación' })).toHaveCount(0)
}

test('HU-06: ocho vistas, navegación real y alcance explícito en todas las resoluciones', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await page.goto(base + '/ingresar')
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  await snapshot(page, 'inicio')
  await login(page, 'VERIFIER')
  for (const [route, title, navName] of views) {
    await navigate(page, navName)
    await expect(page).toHaveURL(base + '/' + route)
    await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible()
    if (route === 'nuevo-analisis') {
      await expect(page.getByLabel('Contenido textual')).toBeEnabled()
      await expect(page.getByRole('button', { name: 'Registrar contenido', exact: true })).toBeEnabled()
    } else if (route === 'bandeja' || route === 'historial') await expect(page.getByText('Aún no tiene análisis registrados.')).toBeVisible()
    else await expect(page.getByText('Funcionalidad pendiente de implementación')).toBeVisible()
    await snapshot(page, route)
    await page.reload()
    await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible()
  }
  expect((await page.context().request.get(api + '/users')).status()).toBe(403)
  await page.goto(base + '/administracion')
  await expect(page.getByRole('heading', { name: 'Acceso no autorizado' })).toBeVisible()
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  await login(page, 'SUPERVISOR')
  await expect(page.getByRole('heading', { name: 'Supervisión', exact: true })).toBeVisible()
  await snapshot(page, 'supervision')
  await page.goto(base + '/resultado')
  await expect(page.getByText('Funcionalidad pendiente de implementación')).toBeVisible()
  expect((await page.context().request.get(api + '/users')).status()).toBe(403)
  await page.goto(base + '/administracion')
  await expect(page.getByRole('heading', { name: 'Acceso no autorizado' })).toBeVisible()
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  await login(page, 'ADMIN')
  await expect(page.getByRole('heading', { name: 'Supervisores y verificadores' })).toBeVisible()
  await expect(page.getByRole('combobox', { name: `Supervisor para ${credentials.VERIFIER.email}` })).toBeVisible()
  await snapshot(page, 'administracion')
  expect((await page.context().request.get(api + '/users')).status()).toBe(200)
  await page.goto(base + '/resultado')
  await expect(page.getByText('Funcionalidad pendiente de implementación')).toBeVisible()
  expect(errors).toEqual([])
})

test('HU-06: teclado, menú, foco, diálogo y tabla operativa con desplazamiento', async ({ page }) => {
  await login(page, 'ADMIN')
  const toggle = page.getByRole('button', { name: 'Menú', exact: true })
  if (await toggle.isVisible()) {
    await toggle.focus()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('dialog', { name: 'Menú de navegación' })).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(toggle).toBeFocused()
    await expect(toggle).toHaveAttribute('aria-expanded', 'false')
  } else await expect(page.locator('.app-sidebar')).toBeVisible()
  const email = credentials.SUPERVISOR.email
  const select = page.getByRole('combobox', { name: `Nuevo rol para ${email}` })
  await select.selectOption('VERIFIER')
  const save = page.getByRole('button', { name: `Guardar rol de ${email}` })
  await save.focus()
  await page.keyboard.press('Enter')
  const dialog = page.getByRole('alertdialog')
  await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('button', { name: 'Cancelar', exact: true })).toBeFocused()
  await page.keyboard.press('Shift+Tab')
  await expect(dialog.getByRole('button', { name: 'Confirmar cambio', exact: true })).toBeFocused()
  await page.keyboard.press('Escape')
  await expect(dialog).toHaveCount(0)
  await expect(save).toBeFocused()
  await select.selectOption('SUPERVISOR')
  const table = page.getByLabel('Tabla de usuarios, desplazamiento horizontal disponible')
  await table.focus()
  const metrics = await table.evaluate(el => ({ scroll: el.scrollWidth, width: el.clientWidth }))
  if (metrics.scroll > metrics.width) {
    await table.press('ArrowRight')
    await expect.poll(() => table.evaluate(el => el.scrollLeft)).toBeGreaterThan(0)
    await table.evaluate(el => { el.scrollLeft = el.scrollWidth })
    const last = table.locator('th').last()
    const bounds = await last.boundingBox()
    expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(page.viewportSize()!.width)
  }
  await noOverflow(page)
})

test('HU-06: roles y jerarquía conservan acciones reales desde el layout', async ({ page }) => {
  await login(page, 'ADMIN')
  const email = credentials.SUPERVISOR.email
  const role = page.getByRole('combobox', { name: `Nuevo rol para ${email}` })
  for (const next of ['VERIFIER', 'SUPERVISOR']) {
    await role.selectOption(next)
    await page.getByRole('button', { name: `Guardar rol de ${email}` }).click()
    const saved = page.waitForResponse(r => r.url().endsWith('/role') && r.request().method() === 'PATCH')
    await page.getByRole('button', { name: 'Confirmar cambio', exact: true }).click()
    expect((await saved).status()).toBe(200)
    await page.reload()
    await expect(role).toHaveValue(next)
  }
  const verifier = credentials.VERIFIER.email
  const selector = page.getByRole('combobox', { name: `Supervisor para ${verifier}` })
  for (const key of ['SUPERVISOR', 'SUPERVISOR2']) {
    const candidates = await (await page.context().request.get(api + '/users/supervision')).json()
    const supervisor = candidates.supervisors.find((s: { email: string }) => s.email === credentials[key].email)
    await selector.selectOption(supervisor.id)
    await page.getByRole('button', { name: `Guardar supervisor de ${verifier}` }).click()
    const saved = page.waitForResponse(r => r.url().endsWith('/supervisor') && r.request().method() === 'PATCH')
    await page.getByRole('button', { name: 'Confirmar asignación', exact: true }).click()
    expect((await saved).status()).toBe(200)
    await page.reload()
    await expect(selector).toHaveValue(supervisor.id)
  }
  await page.getByRole('combobox', { name: `Nuevo rol para ${credentials.ADMIN.email}` }).selectOption('VERIFIER')
  await page.getByRole('button', { name: `Guardar rol de ${credentials.ADMIN.email}` }).click()
  await page.getByRole('button', { name: 'Confirmar cambio', exact: true }).click()
  await expect(page.getByRole('alert').filter({ hasText: 'Debe conservar al menos un administrador activo' })).toBeVisible()
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  await page.goto(base + '/administracion')
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
})

test('HU-06: URLs directas sin sesión y ruta desconocida conservan protección', async ({ page }) => {
  for (const route of ['historial', 'bandeja', 'nuevo-analisis', 'procesamiento', 'resultado', 'supervision', 'administracion', 'ruta-desconocida']) {
    await page.goto(base + '/' + route)
    await expect(page).toHaveURL(base + '/ingresar')
    await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
    await noOverflow(page)
  }
  expect((await page.context().request.get(api + '/users')).status()).toBe(401)
})
