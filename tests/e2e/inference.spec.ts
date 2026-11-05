// Real application + PostgreSQL + loopback HTTP provider DOUBLE. This is NOT Foundry cloud evidence.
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
async function logout(page: Page) {
  const revoked = page.waitForResponse(r => r.url().endsWith('/auth/logout') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  expect((await revoked).status()).toBe(204)
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
}
async function navigate(page: Page, label: string) {
  const menu = page.getByRole('button', { name: 'Menú', exact: true })
  if (await menu.isVisible()) await menu.click()
  await page.getByRole('navigation').getByRole('link', { name: label, exact: true }).click()
}
async function create(page: Page, raw: string) {
  await navigate(page, 'Nuevo análisis')
  await page.getByLabel('Contenido textual').fill(raw)
  const saved = page.waitForResponse(r => r.url().endsWith('/contents/text') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Registrar contenido', exact: true }).click()
  const record = await (await saved).json()
  await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
  await expect(page.getByText('PENDING', { exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Continuar al procesamiento' }).click()
  return record
}
async function capture(page: Page, label: string) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  if ([390, 1280].includes(page.viewportSize()!.width)) await page.screenshot({ path: `docs/evidencias/hu12-${label}-${page.viewportSize()!.width}.png`, fullPage: true })
}

test('HU-12 E1/E2: HTTP externo controlado, persistencia, doble clic, recarga y salida sin validar', async ({ page, context }) => {
  await login(page)
  let runRequests = 0
  page.on('request', r => { if (r.url().endsWith('/run') && r.method() === 'POST') { runRequests++; expect(r.postDataJSON()).toEqual({}); expect(r.headers()).not.toHaveProperty('authorization') } })
  const record = await create(page, 'TEXTO FICTICIO HU-12. HU12_SLOW. Sin datos personales.')
  await expect(page.getByText(/PROVEEDOR DE PRUEBA CONTROLADO/)).toBeVisible()
  const button = page.getByRole('button', { name: 'Solicitar procesamiento', exact: true })
  await expect(button).toBeEnabled()
  const completed = page.waitForResponse(r => r.url().endsWith('/run'))
  await button.click({ clickCount: 2 })
  await expect(page.getByRole('button', { name: 'Solicitud en curso…' })).toBeDisabled()
  await expect(page.getByTestId('inference-state')).toContainText('RUNNING')
  await capture(page, 'solicitud-controlada')
  const response = await completed
  expect(response.status()).toBe(200)
  const state = await response.json()
  expect(state.analysis_code).toBe(record.analysis_code)
  expect(state.analysis_created_at).toBe(record.analysis_created_at)
  expect(state.metadata.provider_mode).toBe('CONTROLLED_PROVIDER_TEST')
  expect(JSON.stringify(state)).not.toContain('api_key')
  await expect(page.getByTestId('inference-state')).toContainText('RESPONSE_RECEIVED')
  await page.reload()
  await expect(page.getByTestId('inference-state')).toContainText('RESPONSE_RECEIVED')
  await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
  await expect(page.getByTestId('analysis-created-at')).toHaveAttribute('datetime', record.analysis_created_at)
  await page.getByRole('button', { name: 'Ver respuesta técnica sin validar' }).click()
  await expect(page.getByText(/RESPUESTA CONTROLADA HU-12/)).toBeVisible()
  await expect(page.getByRole('heading', { name: /Salida no validada/ })).toBeVisible()
  expect(runRequests).toBe(1)
  await capture(page, 'respuesta-controlada')
  expect((await context.request.get(api + '/analyses/' + record.analysis_id + '/status')).status()).toBe(200)
})

test('HU-12 E3: error externo, caso conservado, estado recargable y privacidad real', async ({ page, context }) => {
  await login(page)
  const record = await create(page, 'TEXTO FICTICIO HU-12. HU12_FAIL. Proveedor controlado no disponible.')
  await expect(page.getByRole('button', { name: 'Solicitar procesamiento', exact: true })).toBeEnabled()
  const failed = page.waitForResponse(r => r.url().endsWith('/run'))
  await page.getByRole('button', { name: 'Solicitar procesamiento', exact: true }).click()
  expect((await failed).status()).toBe(502)
  await expect(page.getByTestId('inference-state')).toContainText('FAILED')
  await page.reload()
  await expect(page.getByTestId('inference-state')).toContainText('FAILED')
  await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
  await expect(page.getByRole('button', { name: 'Solicitar procesamiento', exact: true })).toBeDisabled()
  await capture(page, 'fallo-controlado')
  const unchanged = await (await context.request.get(api + '/contents/' + record.content_id)).json()
  expect(unchanged.raw_text).toContain('HU12_FAIL')
  expect(unchanged.analysis_created_at).toBe(record.analysis_created_at)
  await logout(page)
  expect((await context.request.get(api + '/analyses/' + record.analysis_id + '/status')).status()).toBe(401)
  await login(page, 'ADMIN')
  expect((await context.request.post(api + '/analyses/' + record.analysis_id + '/run', { headers: { Origin: base }, data: {} })).status()).toBe(403)
  await logout(page)
  await login(page, 'VERIFIER2')
  expect((await context.request.get(api + '/analyses/' + record.analysis_id + '/status')).status()).toBe(404)
})
