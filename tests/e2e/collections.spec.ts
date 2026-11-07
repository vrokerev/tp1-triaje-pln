// Real PostgreSQL/API/browser; external inference is explicitly a controlled HTTP server.
import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'
const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
async function login(page: Page, role = 'VERIFIER') {
  await page.goto(base + '/ingresar')
  await page.getByLabel('Correo electrónico').fill(credentials[role].email)
  await page.getByLabel('Contraseña').fill(credentials[role].password)
  await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
  await expect(page.getByText('Sesión iniciada correctamente.')).toBeVisible()
}
async function capture(page: Page, view: string) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  await page.screenshot({ path: `docs/evidencias/integral-${view}-${page.viewportSize()!.width}.png`, fullPage: true })
}

test('HU-06 CA01/02/03 E1/E2/E3: real multicolumn records, pagination, actions and reload', async ({ page, context }) => {
  await login(page)
  const created: { analysis_id: string; analysis_code: string; content_id: string }[] = []
  for (let i = 0; i < 13; i++) {
    const response = await context.request.post(api + '/contents/text', { headers: { Origin: base }, data: { raw_text: `TEXTO FICTICIO colección ${i}. HU13_LOW. Sin inferencia real.`, idempotency_key: crypto.randomUUID() } })
    expect(response.status()).toBe(201); created.push(await response.json())
  }
  const current = created.at(-1)!
  expect((await context.request.post(api + '/analyses/' + current.analysis_id + '/run', { headers: { Origin: base }, data: {} })).status()).toBe(200)
  for (const route of ['bandeja', 'historial']) {
    await page.goto(base + '/' + route)
    const table = page.getByRole('table', { name: route === 'bandeja' ? 'Registros propios de Bandeja' : 'Cronología de registros propios' })
    await expect(table.locator('tbody tr')).toHaveCount(10)
    const row = table.getByRole('row').filter({ hasText: current.analysis_code })
    await expect(row).toContainText('Baja'); await expect(row).toContainText('0 de 100')
    await expect(table).toContainText('Sin puntaje validado')
    const contrast = await table.locator('tbody td').first().evaluate(element => {
      const rgb = (value: string) => (value.match(/[\d.]+/g) || []).slice(0, 3).map(Number)
      const luminance = (color: number[]) => color.map(value => { const c = value / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4 }).reduce((sum, value, i) => sum + value * [.2126, .7152, .0722][i], 0)
      let background: Element | null = element
      while (background?.parentElement && getComputedStyle(background).backgroundColor === 'rgba(0, 0, 0, 0)') background = background.parentElement
      const a = luminance(rgb(getComputedStyle(element).color)), b = luminance(rgb(getComputedStyle(background!).backgroundColor))
      return (Math.max(a, b) + .05) / (Math.min(a, b) + .05)
    })
    expect(contrast).toBeGreaterThanOrEqual(4.5)
    await capture(page, route + '-columnas')
    const region = page.getByRole('region', { name: new RegExp(`Tabla de ${route === 'bandeja' ? 'Bandeja de análisis' : 'Historial'}`) })
    await region.focus(); await expect(region).toBeFocused()
    await page.keyboard.press('End')
    await row.getByRole('link', { name: 'Abrir detalle de ' + current.analysis_code }).scrollIntoViewIfNeeded()
    await expect(row.getByRole('link', { name: 'Abrir detalle de ' + current.analysis_code })).toBeVisible()
    await capture(page, route)
    await page.getByRole('button', { name: 'Página siguiente' }).click()
    await expect(page).toHaveURL(/pagina=2/)
    await expect(table).toContainText(created[0].analysis_code)
    await expect(page.getByRole('heading', { name: route === 'bandeja' ? 'Mis análisis' : 'Análisis registrados', exact: true })).toBeFocused()
    await page.reload(); await expect(table).toContainText(created[0].analysis_code)
    await page.getByRole('button', { name: 'Página anterior' }).click()
    await table.getByRole('link', { name: 'Abrir detalle de ' + current.analysis_code }).click()
    await expect(page.getByTestId('analysis-code')).toHaveText(current.analysis_code)
    await expect(page.getByTestId('priority-score')).toHaveText('0 de 100')
  }
})

test('HU-06 CA04: keyboard/mobile navigation and genuine empty history', async ({ page }) => {
  await login(page, 'VERIFIER2')
  const toggle = page.getByRole('button', { name: 'Menú', exact: true })
  if (await toggle.isVisible()) {
    await toggle.focus(); await page.keyboard.press('Enter')
    await expect(page.getByRole('dialog', { name: 'Menú de navegación' })).toBeVisible()
    await page.keyboard.press('Escape'); await expect(toggle).toBeFocused()
    await toggle.click()
  }
  await page.getByRole('navigation', { name: 'Navegación principal' }).getByRole('link', { name: 'Historial', exact: true }).click()
  await expect(page.getByText('Aún no tiene análisis registrados.')).toBeVisible()
  await capture(page, 'historial-vacio')
})

test('HU-06 security: unauthorized roles and no session cannot list records', async ({ page, context }) => {
  expect((await context.request.get(api + '/analyses/records')).status()).toBe(401)
  for (const role of ['SUPERVISOR', 'ADMIN']) {
    await login(page, role)
    expect((await context.request.get(api + '/analyses/records')).status()).toBe(403)
    await page.goto(base + '/historial')
    await expect(page.getByText(/Esta consulta requiere el rol Verificador/)).toBeVisible()
    const revoked = page.waitForResponse(r => r.url().endsWith('/auth/logout') && r.request().method() === 'POST')
    await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
    expect((await revoked).status()).toBe(204)
    await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  }
})
