import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page, Locator } from '../../frontend/node_modules/@playwright/test'
import { readFileSync } from 'node:fs'
import path from 'node:path'

const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
const full = { context_origin: '  Fuente ficticia Perú 📰\nOrigen declarado, diferente de la URL.  ', context_author: 'Equipo ficticio HU-10', context_channel: 'Canal libre & <prueba>', context_reason: '<script>window.hu10Executed=true</script>\nRevisión técnica ficticia.' }
const labels = { context_origin: 'Origen (opcional)', context_author: 'Autor (opcional)', context_channel: 'Canal (opcional)', context_reason: 'Motivo de revisión (opcional)' }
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
async function form(page: Page, mode: string) {
  await page.goto(base + '/inicio')
  const menu = page.getByRole('button', { name: 'Menú', exact: true })
  if (await menu.isVisible()) await menu.click()
  await page.getByRole('navigation').getByRole('link', { name: 'Nuevo análisis', exact: true }).click()
  await page.getByRole('tab', { name: mode, exact: true }).click()
  return page.getByRole('tabpanel', { name: mode, exact: true })
}
async function fill(scope: Locator, values: Partial<typeof full> = full) {
  for (const [key, value] of Object.entries(values)) await scope.getByLabel(labels[key as keyof typeof full], { exact: true }).fill(value)
}
async function detail(page: Page, values: Partial<typeof full> = full) {
  await expect(page.getByRole('heading', { name: 'Información de contexto' })).toBeVisible()
  for (const key of Object.keys(full) as (keyof typeof full)[]) {
    await expect(page.getByTestId(`stored-${key}`)).toHaveJSProperty('textContent', values[key] ?? 'No especificado')
  }
  expect(await page.evaluate(() => (window as unknown as { hu10Executed?: boolean }).hu10Executed)).toBeUndefined()
  await expect(page.getByText('PENDING', { exact: true })).toBeVisible()
}
async function capture(page: Page, name: string) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  if ([390, 1280].includes(page.viewportSize()!.width)) await page.screenshot({ path: `docs/evidencias/hu10-${name}-${page.viewportSize()!.width}.png`, fullPage: true })
}

test('HU-10 E1/E2/E3 texto: completo, opcional, parcial, teclado, reintento, detalle y recarga', async ({ page, context }) => {
  await login(page)
  let scope = await form(page, 'Texto')
  await scope.getByLabel('Contenido textual').fill('TEXTO FICTICIO HU-10. Perú 📰, sin PLN.')
  await fill(scope)
  const author = scope.getByLabel(labels.context_author, { exact: true })
  await author.focus(); await page.keyboard.press('Tab')
  await expect(scope.getByLabel(labels.context_channel, { exact: true })).toBeFocused()
  await capture(page, 'formulario-texto')
  await context.setOffline(true)
  await scope.getByRole('button', { name: 'Registrar contenido', exact: true }).click()
  await expect(page.getByRole('alert')).toHaveText(/No se pudo confirmar/)
  await expect(scope.getByLabel(labels.context_reason, { exact: true })).toHaveValue(full.context_reason)
  await context.setOffline(false)
  const response = page.waitForResponse(r => r.url().endsWith('/contents/text') && r.request().method() === 'POST')
  await scope.getByRole('button', { name: 'Registrar contenido', exact: true }).click({ clickCount: 2 })
  const saved = await response; expect(saved.status()).toBe(201)
  const request = saved.request().postDataJSON()
  expect((await context.request.post(api + '/contents/text', { headers: { Origin: base }, data: request })).status()).toBe(200)
  expect((await context.request.post(api + '/contents/text', { headers: { Origin: base }, data: { ...request, context_author: 'No sobrescribir' } })).status()).toBe(409)
  await page.getByRole('link', { name: 'Abrir contenido registrado' }).click()
  await detail(page); await page.reload(); await detail(page); await capture(page, 'detalle-texto')
  for (const values of [{}, { context_origin: full.context_origin, context_reason: full.context_reason }]) {
    scope = await form(page, 'Texto')
    await scope.getByLabel('Contenido textual').fill('TEXTO FICTICIO HU-10 con contexto opcional.')
    await fill(scope, values)
    await scope.getByRole('button', { name: 'Registrar contenido', exact: true }).click()
    await page.getByRole('link', { name: 'Abrir contenido registrado' }).click()
    await detail(page, values); await page.reload(); await detail(page, values)
  }
  await capture(page, 'contexto-parcial')
})

test('HU-10 enlace: HTTPS controlado, adopción y fallo con fallback mantienen contexto independiente', async ({ page }) => {
  await login(page)
  for (const automatic of [true, false]) {
    const scope = await form(page, 'Enlace')
    const url = 'https://article-hu08.example.org/' + (automatic ? 'article' : '403')
    await scope.getByLabel('URL de la fuente').fill(url)
    await fill(scope)
    await scope.getByLabel('Texto asociado').fill('Texto manual ficticio de HU-10.')
    await scope.getByRole('button', { name: 'Recuperar texto del enlace' }).click()
    if (automatic) {
      await expect(scope.getByTestId('extraction-preview')).toBeVisible()
      await scope.getByRole('button', { name: 'Usar texto recuperado' }).click()
    } else await expect(scope.getByText(/Extracción fallida/)).toBeVisible()
    await expect(scope.getByLabel(labels.context_origin, { exact: true })).toHaveValue(full.context_origin)
    await scope.getByRole('button', { name: 'Registrar enlace', exact: true }).click()
    await page.getByRole('link', { name: 'Abrir enlace registrado' }).click()
    await detail(page); await expect(page.getByTestId('source-url')).toHaveText(url)
    await expect(page.getByText(automatic ? 'Recuperado automáticamente' : 'Proporcionado manualmente', { exact: true })).toBeVisible()
    await page.reload(); await detail(page)
    if (automatic) await capture(page, 'detalle-enlace')
  }
})

test('HU-10 archivo: contexto/objeto íntegros, recarga, descarga y privacidad', async ({ page, context }) => {
  await login(page)
  const scope = await form(page, 'Archivo / imagen')
  const file = path.resolve(__dirname, '../../docs/material-prueba/hu09/prueba-texto.pdf')
  await expect(scope.getByLabel('Archivo o imagen')).toBeEnabled()
  await scope.getByLabel('Archivo o imagen').setInputFiles(file)
  await fill(scope)
  const response = page.waitForResponse(r => r.url().endsWith('/contents/file') && r.request().method() === 'POST')
  await scope.getByRole('button', { name: 'Adjuntar y registrar caso' }).click()
  const saved = await response; expect(saved.status()).toBe(201)
  const record = await saved.json()
  await page.getByRole('link', { name: 'Abrir adjunto registrado' }).click()
  await detail(page); await page.reload(); await detail(page); await capture(page, 'detalle-archivo')
  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Descargar archivo original' }).click()
  const downloaded = await downloadPromise
  expect(readFileSync((await downloaded.path())!)).toEqual(readFileSync(file))
  await logout(page)
  expect((await context.request.get(api + '/contents/' + record.content_id)).status()).toBe(401)
  await login(page, 'VERIFIER2')
  expect((await context.request.get(api + '/contents/' + record.content_id)).status()).toBe(404)
  expect((await context.request.get(api + '/contents/' + record.content_id + '/file')).status()).toBe(404)
  await logout(page)
  for (const role of ['SUPERVISOR', 'ADMIN']) {
    await login(page, role)
    expect((await context.request.get(api + '/contents/' + record.content_id)).status()).toBe(403)
    await logout(page)
  }
})
