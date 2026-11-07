// Chromium/FastAPI/PostgreSQL are real. External inference uses the explicit HU-13 HTTP double.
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
async function navigate(page: Page, label: string) {
  const menu = page.getByRole('button', { name: 'Menú', exact: true })
  if (await menu.isVisible()) await menu.click()
  await page.getByRole('navigation').getByRole('link', { name: label === 'Bandeja' ? /^Bandeja/ : label, exact: label !== 'Bandeja' }).click()
}
async function create(page: Page, marker: string, run = true) {
  await navigate(page, 'Nuevo análisis')
  await page.getByLabel('Contenido textual').fill(`TEXTO FICTICIO HU-14. ${marker}. Material controlado para revisión humana.`)
  const saved = page.waitForResponse(r => r.url().endsWith('/contents/text') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Registrar contenido', exact: true }).click()
  const record = await (await saved).json()
  if (run) {
    await page.getByRole('link', { name: 'Continuar al procesamiento' }).click()
    const completed = page.waitForResponse(r => r.url().endsWith('/run'))
    await page.getByRole('button', { name: 'Solicitar procesamiento', exact: true }).click()
    expect((await completed).status()).toBe(200)
  }
  return record
}
async function capture(page: Page, label: string) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  for (const locator of [page.getByTestId('analysis-code'), page.getByTestId('recommended-priority')]) {
    if (await locator.count()) expect(await locator.evaluate(e => { const r=e.getBoundingClientRect(); return r.left>=0 && r.right<=innerWidth && e.scrollWidth<=e.clientWidth })).toBe(true)
  }
  for (const link of await page.locator('a.text-link').all()) expect((await link.boundingBox())!.height).toBeGreaterThanOrEqual(44)
  await page.screenshot({ path: `docs/evidencias/hu14-${label}-${page.viewportSize()!.width}.png`, fullPage: true })
}
async function checkPriority(page: Page, label: string) {
  const badge = page.getByTestId('recommended-priority')
  await expect(badge).toHaveCount(1)
  await expect(badge).toBeVisible()
  await expect(badge).toHaveText(label)
  await expect(page.getByText('Prioridad recomendada para revisión humana. No representa una verificación de veracidad.')).toBeVisible()
  await expect(page.locator('.priority-card').getByText(/SIN INFERENCIA REAL/)).toBeVisible()
  await expect.poll(async () => { try { return await badge.evaluate(element => {
    const style = getComputedStyle(element)
    const luminance = (color: string) => {
      const values = (color.match(/[\d.]+/g) || ['0','0','0']).slice(0,3).map(Number).map(v => { const s=v/255; return s<=.04045 ? s/12.92 : ((s+.055)/1.055)**2.4 })
      return .2126*values[0]+.7152*values[1]+.0722*values[2]
    }
    if (!element.isConnected || !style.color || !style.backgroundColor) return 0
    const a=luminance(style.color), b=luminance(style.backgroundColor)
    return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)
  }) } catch { return 0 } }).toBeGreaterThanOrEqual(4.5)
}

test('HU-14 CA01/02/03 E1/E2: tres niveles persistidos, fila→detalle→Resultado, recargas y teclado', async ({ page, context }) => {
  await login(page)
  let runs = 0
  page.on('request', r => { if (r.method() === 'POST' && r.url().endsWith('/run')) runs++ })
  for (const [marker, label] of [['HU13_HIGH','Alta'],['HU13_MEDIUM','Media'],['HU13_LOW','Baja']]) {
    const record = await create(page, marker)
    await page.getByRole('link', { name: 'Ver resultado del análisis' }).click()
    await checkPriority(page, label)
    await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
    await expect(page.getByTestId('analysis-created-at')).toHaveAttribute('datetime', record.analysis_created_at)
    await capture(page, label.toLowerCase())
    const summary = page.locator('summary')
    await summary.focus()
    await page.keyboard.press('Tab'); await page.keyboard.press('Shift+Tab')
    await expect(summary).toBeFocused()
    expect(await summary.evaluate(e => parseFloat(getComputedStyle(e).outlineWidth))).toBeGreaterThanOrEqual(2)
    await page.keyboard.press('Enter')
    await expect(page.getByTestId('normalized-document')).toBeVisible()
    await expect(page.getByTestId('normalized-document')).toContainText('"priority_score"')
    await page.keyboard.press('Enter')
    await page.reload(); await checkPriority(page, label)
    await navigate(page, 'Bandeja')
    await page.getByLabel('Código del análisis').fill(record.analysis_code)
    await page.getByRole('button', { name: 'Consultar código' }).click()
    await expect(page.getByRole('table', { name: 'Resultado de consulta individual por código' })).toBeVisible()
    await checkPriority(page, label)
    await page.reload(); await checkPriority(page, label)
    if (label === 'Alta') await capture(page, 'consulta-individual')
    await page.getByRole('link', { name: 'Abrir detalle del análisis' }).click()
    await expect(page).toHaveURL(base + '/contenidos/' + record.content_id)
    await expect(page.getByRole('heading', { name: 'Contenido registrado', exact: true })).toBeVisible()
    await checkPriority(page, label)
    await expect(page.getByTestId('registered-text')).toContainText(marker)
    await page.getByRole('link', { name: 'Ver resultado del análisis' }).click()
    await checkPriority(page, label)
    const doc = await context.request.get(api + '/analyses/' + record.analysis_id + '/normalized-result')
    expect(doc.status()).toBe(200); expect((await doc.json()).priority_label).toBe(label)
  }
  expect(runs).toBe(3)
})

test('HU-14 CA04/E3: pendiente e inválido conservan identidad sin inventar prioridad', async ({ page, context }) => {
  await login(page)
  for (const [marker,run,status] of [['HU14_PENDING',false,'NOT_STARTED'],['HU13_SCORE_BAD',true,'INVALID']] as const) {
    const record = await create(page, marker, run)
    await page.goto(base + '/resultado?analisis=' + record.analysis_id)
    await expect(page.getByText('Estado de normalización: ' + status)).toBeVisible()
    await expect(page.getByText('Sin prioridad disponible', { exact: true })).toBeVisible()
    await expect(page.getByTestId('recommended-priority')).toHaveCount(0)
    await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
    await capture(page, run ? 'invalido' : 'pendiente')
    await page.reload()
    await expect(page.getByText('Sin prioridad disponible', { exact: true })).toBeVisible()
    await navigate(page, 'Bandeja')
    await page.getByLabel('Código del análisis').fill(record.analysis_code)
    await page.getByRole('button', { name: 'Consultar código' }).click()
    await expect(page.getByRole('table')).toBeVisible()
    await expect(page.getByTestId('recommended-priority')).toHaveCount(0)
    expect((await context.request.get(api + '/analyses/' + record.analysis_id + '/normalized-result')).status()).toBe(409)
  }
})

test('HU-14: sesión, roles, propiedad y código protegen las recomendaciones reales', async ({ page, context }) => {
  await login(page)
  const record = await create(page, 'HU13_HIGH')
  const paths = ['/analyses/' + record.analysis_id + '/normalized-result','/analyses/by-code/' + record.analysis_code,'/contents/' + record.content_id]
  const revoked = page.waitForResponse(r => r.url().endsWith('/auth/logout') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  expect((await revoked).status()).toBe(204)
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  for (const path of paths) expect((await context.request.get(api + path)).status()).toBe(401)
  await page.goto(base + '/resultado?analisis=' + record.analysis_id)
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  for (const role of ['ADMIN','SUPERVISOR','VERIFIER2']) {
    await login(page, role)
    for (const path of paths) {
      const response = await context.request.get(api + path)
      expect(response.status()).toBe(role === 'VERIFIER2' ? 404 : 403)
      expect(await response.text()).not.toContain('priority_label')
      expect(response.headers()['cache-control']).toBe('no-store')
    }
    const revoked = page.waitForResponse(r => r.url().endsWith('/auth/logout') && r.request().method() === 'POST')
    await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
    expect((await revoked).status()).toBe(204)
    await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  }
})
