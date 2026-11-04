import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import path from 'node:path'

const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
const samples = path.resolve(__dirname, '../../docs/material-prueba/hu09')
async function login(page: Page, role: string) {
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
async function form(page: Page) {
  await page.goto(base + '/inicio')
  const toggle = page.getByRole('button', { name: 'Menú', exact: true })
  if (await toggle.isVisible()) await toggle.click()
  await page.getByRole('navigation').getByRole('link', { name: 'Nuevo análisis', exact: true }).click()
  await page.getByRole('tab', { name: 'Archivo / imagen', exact: true }).click()
  await expect(page.getByLabel('Archivo o imagen')).toBeEnabled()
}
async function capture(page: Page, name: string) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  if ([390, 1280].includes(page.viewportSize()!.width)) await page.screenshot({ path: `docs/evidencias/hu09-${name}-${page.viewportSize()!.width}.png`, fullPage: true })
}

test('HU-09 E1/E2: cuatro formatos, OCR real, almacenamiento, detalle, recarga y descarga idéntica', async ({ page, context }) => {
  const errors: string[] = []; page.on('pageerror', error => errors.push(error.message))
  await login(page, 'VERIFIER')
  for (const file of ['prueba-texto.pdf', 'prueba-parrafos-tabla.docx', 'prueba-texto.jpg', 'prueba-texto.png']) {
    await form(page)
    await page.getByLabel('Archivo o imagen').setInputFiles(path.join(samples, file))
    const savedResponse = page.waitForResponse(r => r.url().endsWith('/contents/file') && r.request().method() === 'POST')
    await page.getByRole('button', { name: 'Adjuntar y registrar caso' }).click({ clickCount: 2 })
    const response = await savedResponse; expect(response.status()).toBe(201)
    const record = await response.json()
    expect(record.extraction_status).toBe('READY'); expect(record.analysis_status).toBe('PENDING')
    await expect(page.getByText(/Archivo registrado correctamente/)).toBeVisible()
    await expect(page.getByTestId('file-extracted-text')).not.toBeEmpty()
    if (file.endsWith('.pdf')) await capture(page, 'confirmacion')
    await page.getByRole('link', { name: 'Abrir adjunto registrado' }).click()
    await expect(page.getByText(file, { exact: true })).toBeVisible()
    await page.reload()
    await expect(page.getByTestId('registered-text')).not.toBeEmpty()
    await expect(page.getByText('PENDING', { exact: true })).toBeVisible()
    const downloadPromise = page.waitForEvent('download')
    await page.getByRole('button', { name: 'Descargar archivo original' }).click()
    const downloaded = await downloadPromise
    expect(downloaded.suggestedFilename()).toBe(file)
    const downloadedPath = await downloaded.path()
    expect(createHash('sha256').update(readFileSync(downloadedPath!)).digest('hex')).toBe(createHash('sha256').update(readFileSync(path.join(samples, file))).digest('hex'))
    const direct = await context.request.get(api + '/contents/' + record.content_id + '/file')
    expect(direct.status()).toBe(200)
    expect(await direct.body()).toEqual(readFileSync(path.join(samples, file)))
    if (file.endsWith('.pdf')) await capture(page, 'detalle')
    if (file.endsWith('.png')) await capture(page, 'ocr')
  }
  expect(errors).toEqual([])
})

test('HU-09 E3/E4: inválido, ausencia de texto, offline/reintento y descarga privada por sesión/rol', async ({ page, context }) => {
  await login(page, 'VERIFIER'); await form(page)
  const input = page.getByLabel('Archivo o imagen')
  await input.setInputFiles(path.join(samples, 'prueba-incompatible.txt'))
  await page.getByRole('button', { name: 'Adjuntar y registrar caso' }).click()
  await expect(page.getByRole('alert')).toHaveText(/Tipos permitidos/)
  await capture(page, 'rechazo')
  await input.setInputFiles(path.join(samples, 'prueba-sin-texto.pdf'))
  await context.setOffline(true)
  await page.getByRole('button', { name: 'Adjuntar y registrar caso' }).click()
  await expect(page.getByRole('alert')).toHaveText(/No se pudo confirmar/)
  await expect(page.getByText('prueba-sin-texto.pdf', { exact: true })).toBeVisible()
  await context.setOffline(false)
  const response = page.waitForResponse(r => r.url().endsWith('/contents/file') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Adjuntar y registrar caso' }).click()
  const saved = await response; expect(saved.status()).toBe(201)
  const record = await saved.json(); expect(record.extraction_status).toBe('NO_TEXT')
  await expect(page.getByText(/No se inventaron contenido/)).toBeVisible()
  await capture(page, 'sin-texto')
  await page.getByRole('link', { name: 'Abrir adjunto registrado' }).click()
  await page.reload()
  await expect(page.getByText(/No hay texto utilizable preparado/)).toBeVisible()
  await expect(page.getByTestId('registered-text')).toHaveCount(0)
  await page.getByRole('link', { name: 'Continuar al procesamiento' }).click()
  await expect(page.getByText(/No hay texto utilizable preparado/)).toBeVisible()
  await expect(page.getByText('PENDING', { exact: true })).toBeVisible()
  await expect(page.getByTestId('registered-text')).toHaveCount(0)
  await logout(page)
  expect((await context.request.get(api + '/contents/' + record.content_id + '/file')).status()).toBe(401)
  await login(page, 'VERIFIER2')
  expect((await context.request.get(api + '/contents/' + record.content_id + '/file')).status()).toBe(404)
  await logout(page)
  for (const role of ['SUPERVISOR', 'ADMIN']) {
    await login(page, role)
    expect((await context.request.get(api + '/contents/' + record.content_id + '/file')).status()).toBe(403)
    await page.goto(base + '/nuevo-analisis')
    await expect(page.getByRole('heading', { name: 'Acceso no autorizado' })).toBeVisible()
    await logout(page)
  }
})
