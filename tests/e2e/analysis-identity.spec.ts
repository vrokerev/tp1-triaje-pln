import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'
import { readFileSync } from 'node:fs'
import path from 'node:path'

const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
interface Record { content_id: string; analysis_id: string; analysis_code: string; analysis_created_at: string; analysis_status: string }
async function login(page: Page, role = 'VERIFIER') {
  await page.goto(base + '/ingresar')
  await page.getByLabel('Correo electrónico').fill(credentials[role].email)
  await page.getByLabel('Contraseña').fill(credentials[role].password)
  await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
  await expect(page.getByText('Sesión iniciada correctamente.')).toBeVisible()
}
async function logout(page: Page) {
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
}
async function navigate(page: Page, label: string) {
  const menu = page.getByRole('button', { name: 'Menú', exact: true })
  if (await menu.isVisible()) await menu.click()
  await page.getByRole('navigation').getByRole('link', { name: label, exact: true }).click()
}
async function form(page: Page, mode: string) {
  await page.goto(base + '/inicio')
  await navigate(page, 'Nuevo análisis')
  await page.getByRole('tab', { name: mode, exact: true }).click()
  return page.getByRole('tabpanel', { name: mode, exact: true })
}
async function identity(page: Page, record: Record) {
  expect(record.analysis_code).toMatch(/^AN-[0-9]{12}$/)
  await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
  await expect(page.getByTestId('analysis-created-at')).toHaveAttribute('datetime', record.analysis_created_at)
  await expect(page.getByText(/hora de Perú/).first()).toBeVisible()
  await expect(page.getByText('PENDING', { exact: true })).toBeVisible()
}
async function capture(page: Page, label: string) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  if ([390, 1280].includes(page.viewportSize()!.width)) await page.screenshot({ path: `docs/evidencias/hu11-${label}-${page.viewportSize()!.width}.png`, fullPage: true })
}

test('HU-11 E1/E2/E3 texto: códigos distintos, fecha persistida, retry, detalle/procesamiento y Bandeja', async ({ page, context }) => {
  await login(page)
  const codes = []
  for (let index = 0; index < 2; index++) {
    const scope = await form(page, 'Texto')
    await scope.getByLabel('Contenido textual').fill(`TEXTO FICTICIO HU-11 número ${index + 1}; sin PLN.`)
    await scope.getByLabel('Origen (opcional)', { exact: true }).fill('Origen ficticio HU-11')
    const response = page.waitForResponse(r => r.url().endsWith('/contents/text') && r.request().method() === 'POST')
    await scope.getByRole('button', { name: 'Registrar contenido', exact: true }).click({ clickCount: 2 })
    const saved = await response; expect(saved.status()).toBe(201)
    const record = await saved.json() as Record
    codes.push(record.analysis_code)
    await identity(page, record)
    if (index === 0) await capture(page, 'confirmacion-texto')
    const replay = await context.request.post(api + '/contents/text', { headers: { Origin: base }, data: saved.request().postDataJSON() })
    expect(replay.status()).toBe(200)
    expect(await replay.json()).toMatchObject({ analysis_code: record.analysis_code, analysis_created_at: record.analysis_created_at })
    await page.getByRole('link', { name: 'Abrir contenido registrado' }).click()
    await identity(page, record); await page.reload(); await identity(page, record)
    await expect(page.getByTestId('stored-context_origin')).toHaveText('Origen ficticio HU-11')
    if (index === 0) await capture(page, 'detalle-texto')
    await page.getByRole('link', { name: 'Continuar al procesamiento' }).click()
    await identity(page, record)
    await expect(page.getByText(/Esta pantalla no envía contenido a un modelo/)).toBeVisible()
    await navigate(page, 'Bandeja Pendiente')
    await page.getByLabel('Código del análisis', { exact: true }).fill(record.analysis_code)
    await page.getByRole('button', { name: 'Consultar código', exact: true }).click()
    await identity(page, record)
    if (index === 0) await capture(page, 'consulta-bandeja')
    await page.getByRole('link', { name: 'Abrir detalle del análisis' }).click()
    await page.reload(); await identity(page, record)
  }
  expect(new Set(codes).size).toBe(2)
})

test('HU-11 enlace: extracción real controlada, código/fecha estables y consulta privada', async ({ page, context }) => {
  await login(page)
  const scope = await form(page, 'Enlace')
  const url = 'https://article-hu08.example.org/article'
  await scope.getByLabel('URL de la fuente').fill(url)
  await scope.getByRole('button', { name: 'Recuperar texto del enlace' }).click()
  await expect(scope.getByTestId('extraction-preview')).toBeVisible()
  await scope.getByRole('button', { name: 'Usar texto recuperado' }).click()
  const response = page.waitForResponse(r => r.url().endsWith('/contents/url') && r.request().method() === 'POST')
  await scope.getByRole('button', { name: 'Registrar enlace', exact: true }).click()
  const saved = await response; expect(saved.status()).toBe(201)
  const record = await saved.json() as Record
  await identity(page, record); await capture(page, 'confirmacion-enlace')
  await page.getByRole('link', { name: 'Abrir enlace registrado' }).click()
  await page.reload(); await identity(page, record)
  await expect(page.getByTestId('source-url')).toHaveText(url)
  await expect(page.getByText('Recuperado automáticamente', { exact: true })).toBeVisible()
  await logout(page)
  expect((await context.request.get(api + '/analyses/by-code/' + record.analysis_code)).status()).toBe(401)
  await login(page, 'VERIFIER2')
  const forbidden = await context.request.get(api + '/analyses/by-code/' + record.analysis_code)
  const missing = await context.request.get(api + '/analyses/by-code/AN-999999999999')
  expect(forbidden.status()).toBe(404); expect(await forbidden.json()).toEqual(await missing.json())
  await page.goto(base + '/bandeja')
  await page.getByLabel('Código del análisis', { exact: true }).fill(record.analysis_code)
  await page.getByRole('button', { name: 'Consultar código', exact: true }).click()
  await expect(page.getByRole('alert')).toHaveText(/Análisis no disponible/)
})

test('HU-11 archivo: original intacto, fecha/código visibles, retry tras red y recarga', async ({ page, context }) => {
  await login(page)
  const scope = await form(page, 'Archivo / imagen')
  const sample = path.resolve(__dirname, '../../docs/material-prueba/hu09/prueba-texto.pdf')
  await expect(scope.getByLabel('Archivo o imagen')).toBeEnabled()
  await scope.getByLabel('Archivo o imagen').setInputFiles(sample)
  await scope.getByLabel('Motivo de revisión (opcional)', { exact: true }).fill('Demostración ficticia HU-11')
  await context.setOffline(true)
  await scope.getByRole('button', { name: 'Adjuntar y registrar caso' }).click()
  await expect(page.getByRole('alert')).toHaveText(/No se pudo confirmar/)
  await context.setOffline(false)
  const response = page.waitForResponse(r => r.url().endsWith('/contents/file') && r.request().method() === 'POST')
  await scope.getByRole('button', { name: 'Adjuntar y registrar caso' }).click()
  const saved = await response; expect(saved.status()).toBe(201)
  const record = await saved.json() as Record
  await identity(page, record); await capture(page, 'confirmacion-archivo')
  await page.getByRole('link', { name: 'Abrir adjunto registrado' }).click()
  await identity(page, record); await page.reload(); await identity(page, record)
  await expect(page.getByTestId('stored-context_reason')).toHaveText('Demostración ficticia HU-11')
  await capture(page, 'detalle-archivo')
  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Descargar archivo original' }).click()
  const downloaded = await downloadPromise
  expect(readFileSync((await downloaded.path())!)).toEqual(readFileSync(sample))
})
