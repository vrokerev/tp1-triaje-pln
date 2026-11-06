import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'

const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
const url = 'https://article-hu08.example.org/article?tema=Perú#fuente'
async function logout(page: Page) {
  const revoked = page.waitForResponse(r => r.url().endsWith('/auth/logout') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  expect((await revoked).status()).toBe(204)
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
}
async function login(page: Page, role: string) {
  await page.goto(base + '/ingresar')
  await page.getByLabel('Correo electrónico').fill(credentials[role].email)
  await page.getByLabel('Contraseña').fill(credentials[role].password)
  await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
  await expect(page.getByText('Sesión iniciada correctamente.')).toBeVisible()
}
async function capture(page: Page, name: string) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  if ([390, 1280].includes(page.viewportSize()!.width)) await page.screenshot({ path: `docs/evidencias/hu08-${name}-${page.viewportSize()!.width}.png`, fullPage: true })
}
async function newLink(page: Page) {
  const toggle = page.getByRole('button', { name: 'Menú', exact: true })
  if (await toggle.isVisible()) await toggle.click()
  await page.getByRole('navigation').getByRole('link', { name: 'Nuevo análisis', exact: true }).click()
  await page.getByRole('tab', { name: 'Enlace', exact: true }).click()
}

test('HU-08 E1: HTTPS real controlado, adopción, registro, consulta y persistencia tras recarga', async ({ page, context }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await login(page, 'VERIFIER'); await newLink(page)
  await page.getByLabel('URL de la fuente').fill(url)
  await page.getByLabel('Texto asociado').fill('Borrador manual que no se sobrescribe.')
  await page.getByRole('button', { name: 'Recuperar texto del enlace' }).click()
  await expect(page.getByTestId('extraction-preview')).toContainText('CONTENIDO CONTROLADO DE PRUEBA HU-08.')
  await expect(page.getByLabel('Texto asociado')).toHaveValue('Borrador manual que no se sobrescribe.')
  await capture(page, 'preview')
  await page.getByRole('button', { name: 'Usar texto recuperado' }).click()
  const text = await page.getByLabel('Texto asociado').inputValue()
  const response = page.waitForResponse(r => r.url().endsWith('/contents/url') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Registrar enlace', exact: true }).dblclick()
  const saved = await response; expect(saved.status()).toBe(201)
  const record = await saved.json()
  await expect(page.getByText(/Enlace registrado correctamente/)).toBeVisible()
  await capture(page, 'confirmacion')
  expect((await context.request.post(api + '/contents/url', { headers: { Origin: base }, data: saved.request().postDataJSON() })).status()).toBe(200)
  await page.getByRole('link', { name: 'Abrir enlace registrado' }).click()
  await expect(page.getByTestId('source-url')).toHaveText(url)
  await expect(page.getByTestId('registered-text')).toHaveText(text)
  await expect(page.getByText('Recuperado automáticamente', { exact: true })).toBeVisible()
  await page.reload()
  await expect(page.getByTestId('source-url')).toHaveText(url)
  await expect(page.getByText('PENDING', { exact: true })).toBeVisible()
  await capture(page, 'detalle')
  expect((await context.request.get(api + '/contents/' + record.content_id)).status()).toBe(200)
  expect(errors).toEqual([])
})

test('HU-08 E2/E3: formato inválido, extracción fallida, fallback, red y privacidad por rol', async ({ page, context }) => {
  await login(page, 'VERIFIER'); await newLink(page)
  const field = page.getByLabel('URL de la fuente')
  await field.fill('ftp://example.org/')
  await page.getByRole('button', { name: 'Recuperar texto del enlace' }).click()
  await expect(page.getByRole('alert')).toHaveText(/URL HTTP o HTTPS/)
  await field.fill('https://article-hu08.example.org/403')
  await page.getByLabel('Texto asociado').fill('TEXTO MANUAL CONTROLADO HU-08: Perú 📰.')
  await page.getByRole('button', { name: 'Recuperar texto del enlace' }).click()
  await expect(page.getByText(/Extracción fallida/)).toBeVisible()
  await expect(page.getByLabel('Texto asociado')).toHaveValue('TEXTO MANUAL CONTROLADO HU-08: Perú 📰.')
  await capture(page, 'fallback')
  const bodies: { idempotency_key: string }[] = []
  page.on('request', request => { if (request.url().endsWith('/contents/url') && request.method() === 'POST') bodies.push(request.postDataJSON()) })
  await context.setOffline(true)
  await page.getByRole('button', { name: 'Registrar enlace', exact: true }).click()
  await expect(page.getByRole('alert')).toHaveText(/No se pudo confirmar/)
  await context.setOffline(false)
  const response = page.waitForResponse(r => r.url().endsWith('/contents/url') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Registrar enlace', exact: true }).click()
  const saved = await response; expect(saved.status()).toBe(201)
  const record = await saved.json()
  expect(record.text_origin).toBe('MANUAL'); expect(record.extraction_status).toBe('NOT_REQUESTED')
  expect(bodies[0].idempotency_key).toBe(bodies[1].idempotency_key)
  await page.getByRole('link', { name: 'Abrir enlace registrado' }).click()
  await page.reload()
  await expect(page.getByTestId('registered-text')).toContainText('TEXTO MANUAL CONTROLADO HU-08')
  await expect(page.getByText('Proporcionado manualmente', { exact: true })).toBeVisible()
  await logout(page)
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  expect((await context.request.get(api + '/contents/' + record.content_id)).status()).toBe(401)
  await page.goto(base + '/nuevo-analisis')
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  await login(page, 'VERIFIER2')
  expect((await context.request.get(api + '/contents/' + record.content_id)).status()).toBe(404)
  await logout(page)
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  for (const role of ['SUPERVISOR', 'ADMIN']) {
    await login(page, role)
    expect((await context.request.post(api + '/contents/url/extract', { headers: { Origin: base }, data: { source_url: url } })).status()).toBe(403)
    expect((await context.request.post(api + '/contents/url', { headers: { Origin: base }, data: { source_url: url, raw_text: 'No autorizado', text_origin: 'MANUAL', idempotency_key: crypto.randomUUID() } })).status()).toBe(403)
    await page.goto(base + '/nuevo-analisis')
    await expect(page.getByRole('heading', { name: 'Acceso no autorizado' })).toBeVisible()
    await logout(page)
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  }
})
