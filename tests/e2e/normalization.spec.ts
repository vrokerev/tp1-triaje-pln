// Real FastAPI/PostgreSQL + HTTP provider DOUBLE. No genuine Foundry calls.
import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'
const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
const legacy = JSON.parse(process.env.HU13_LEGACY_CONTENTS || '{}')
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
  await page.getByRole('navigation').getByRole('link', { name: label, exact: true }).click()
}
async function create(page: Page, marker: string) {
  await navigate(page, 'Nuevo análisis')
  await page.getByLabel('Contenido textual').fill(`TEXTO FICTICIO HU-13. ${marker}. Material original controlado, sin datos sensibles.`)
  const saved = page.waitForResponse(r => r.url().endsWith('/contents/text') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Registrar contenido', exact: true }).click()
  const record = await (await saved).json()
  await expect(page.getByText('PENDING', { exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Continuar al procesamiento' }).click()
  await expect(page.getByRole('button', { name: 'Solicitar procesamiento', exact: true })).toBeEnabled()
  const completed = page.waitForResponse(r => r.url().endsWith('/run'))
  await page.getByRole('button', { name: 'Solicitar procesamiento', exact: true }).click({ clickCount: 2 })
  expect((await completed).status()).toBe(200)
  return record
}
async function capture(page: Page, label: string) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  if ([390, 1280].includes(page.viewportSize()!.width)) await page.screenshot({ path: `docs/evidencias/hu13-${label}-${page.viewportSize()!.width}.png`, fullPage: true })
}
test('HU-13 E1: JSON válido automático, resultado técnico, recarga y permisos reales', async ({ page, context }) => {
  await login(page)
  let runs = 0
  page.on('request', r => { if (r.url().endsWith('/run') && r.method() === 'POST') runs++ })
  const record = await create(page, 'HU13_HIGH HU12_SLOW')
  await expect(page.getByTestId('normalization-state')).toHaveText('Estado de normalización: VALID')
  await capture(page, 'procesamiento-valido')
  const raw = await (await context.request.get(api + '/analyses/' + record.analysis_id + '/technical-result')).json()
  await page.getByRole('link', { name: 'Ver resultado del análisis' }).click()
  await page.getByText('Inspeccionar campos técnicos de HU-13').click()
  const block = page.getByTestId('normalized-document')
  await expect(block).toContainText('"priority_label": "Alta"')
  await expect(block).toContainText('"priority_score": 83')
  await expect(page.getByText(/SIN INFERENCIA REAL/)).toBeVisible()
  await expect(page.getByText(/no es porcentaje de falsedad/)).toBeVisible()
  await page.reload()
  await page.getByText('Inspeccionar campos técnicos de HU-13').click()
  await expect(block).toContainText('tp1-triage-normalization-v1')
  await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
  await expect(page.getByTestId('analysis-created-at')).toHaveAttribute('datetime', record.analysis_created_at)
  expect((await (await context.request.get(api + '/analyses/' + record.analysis_id + '/technical-result')).json()).unvalidated_output).toBe(raw.unvalidated_output)
  expect(runs).toBe(1)
  await capture(page, 'resultado-estructurado')
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  expect((await context.request.get(api + '/analyses/' + record.analysis_id + '/normalized-result')).status()).toBe(401)
  await login(page, 'ADMIN')
  expect((await context.request.get(api + '/analyses/' + record.analysis_id + '/normalized-result')).status()).toBe(403)
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  await login(page, 'VERIFIER2')
  expect((await context.request.get(api + '/analyses/' + record.analysis_id + '/normalized-result')).status()).toBe(404)
})
test('HU-13 E2/E3: score fuera de rango y prioridad desconocida, raw intacto y sin resultado fabricado', async ({ page, context }) => {
  await login(page)
  for (const marker of ['HU13_SCORE_BAD', 'HU13_PRIORITY_BAD']) {
    const record = await create(page, marker)
    await expect(page.getByTestId('normalization-state')).toHaveText('Estado de normalización: INVALID')
    await expect(page.getByRole('alert')).toContainText(marker.includes('SCORE') ? 'score recibido es inválido' : 'prioridad recibida es inválida')
    expect(await page.getByRole('link', { name: 'Ver resultado del análisis' }).count()).toBe(0)
    expect((await context.request.get(api + '/analyses/' + record.analysis_id + '/normalized-result')).status()).toBe(409)
    await page.getByRole('button', { name: 'Ver respuesta técnica sin validar' }).click()
    await expect(page.getByRole('heading', { name: /Salida no validada/ })).toBeVisible()
    await page.reload()
    await expect(page.getByTestId('normalization-state')).toHaveText('Estado de normalización: INVALID')
    await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
    await expect(page.getByTestId('analysis-created-at')).toHaveAttribute('datetime', record.analysis_created_at)
    if (marker === 'HU13_SCORE_BAD') await capture(page, 'normalizacion-rechazada')
  }
})
test('HU-13: Media/Baja, lista vacía y HTML como texto en vista técnica', async ({ page }) => {
  await login(page)
  for (const [marker, label] of [['HU13_MEDIUM','Media'], ['HU13_LOW','Baja'], ['HU13_EMPTY','Baja'], ['HU13_MALICIOUS','Alta']]) {
    await create(page, marker)
    await page.getByRole('link', { name: 'Ver resultado del análisis' }).click()
    await page.getByText('Inspeccionar campos técnicos de HU-13').click()
    await expect(page.getByTestId('normalized-document')).toContainText(`"priority_label": "${label}"`)
    if (marker === 'HU13_EMPTY') await expect(page.getByTestId('normalized-document')).toContainText('"indicators": []')
    if (marker === 'HU13_MALICIOUS') {
      await expect(page.getByTestId('normalized-document')).toContainText('<img src=x')
      expect(await page.locator('img[src=x]').count()).toBe(0)
      expect(await page.evaluate(() => (window as Window & { hu13Executed?: boolean }).hu13Executed)).toBeUndefined()
    }
    await capture(page, 'tipos-validos')
  }
})
test('HU-13: respuesta histórica guardada se valida por doble clic sin una nueva inferencia', async ({ page }) => {
  await login(page)
  let runs = 0; let normalizations = 0
  page.on('request', r => { if (r.method() === 'POST' && r.url().endsWith('/run')) runs++; if (r.method() === 'POST' && r.url().endsWith('/normalize')) normalizations++ })
  await page.goto(base + '/procesamiento?contenido=' + legacy[String(page.viewportSize()!.width)])
  const button = page.getByRole('button', { name: 'Validar respuesta almacenada' })
  await expect(button).toBeEnabled()
  await button.click({ clickCount: 2 })
  await expect(page.getByTestId('normalization-state')).toHaveText('Estado de normalización: VALID')
  await page.getByRole('link', { name: 'Ver resultado del análisis' }).click()
  await page.getByText('Inspeccionar campos técnicos de HU-13').click()
  await expect(page.getByTestId('normalized-document')).toContainText('"priority_level": "HIGH"')
  expect(runs).toBe(0); expect(normalizations).toBe(1)
  await capture(page, 'respuesta-historica')
})
