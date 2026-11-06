import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'

const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
const sample = '  EJEMPLO TÉCNICO HU-07 — no es una noticia ni un resultado de IA.\nPerú: ¿qué ocurrió? 📰 áéíóú, Ñ.\n<script>window.hu07Executed = true</script> & <b>texto literal</b>  '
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
  if ([390, 1280].includes(page.viewportSize()!.width)) await page.screenshot({ path: `docs/evidencias/hu07-${name}-${page.viewportSize()!.width}.png`, fullPage: true })
}

test('HU-07 E1/E2/E3: registro, fallo de red, reintento, doble clic, consulta y procesamiento pendiente', async ({ page, context }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await login(page, 'VERIFIER')
  const toggle = page.getByRole('button', { name: 'Menú', exact: true })
  if (await toggle.isVisible()) await toggle.click()
  await page.getByRole('navigation').getByRole('link', { name: 'Nuevo análisis', exact: true }).click()
  await page.getByRole('tab', { name: 'Texto', exact: true }).click()
  const field = page.getByLabel('Contenido textual')
  const send = page.getByRole('button', { name: 'Registrar contenido', exact: true })
  for (const invalid of ['', ' \n\t ']) {
    await field.fill(invalid)
    await send.click()
    await expect(page.getByRole('alert')).toHaveText(/obligatorio/)
  }
  await field.fill(sample)
  await capture(page, 'formulario')
  const requests: { raw_text: string; idempotency_key: string }[] = []
  page.on('request', request => { if (request.method() === 'POST' && request.url().endsWith('/contents/text')) requests.push(request.postDataJSON()) })
  // Fallo de transporte real en Chromium; no se simula una respuesta del backend.
  await context.setOffline(true)
  await send.click()
  await expect(page.getByRole('alert')).toHaveText(/No se pudo confirmar/)
  await expect(field).toHaveValue(sample)
  await context.setOffline(false)
  const saved = page.waitForResponse(response => response.url().endsWith('/contents/text') && response.request().method() === 'POST')
  await send.dblclick()
  const response = await saved
  expect(response.status()).toBe(201)
  const record = await response.json()
  await expect(page.getByRole('status').filter({ hasText: 'Contenido registrado correctamente' })).toBeVisible()
  expect(requests).toHaveLength(2) // Un intento offline y una única escritura ante doble clic.
  expect(requests[0].idempotency_key).toBe(requests[1].idempotency_key)
  await expect(field).toHaveValue(sample)
  await capture(page, 'confirmacion')
  const replays = await Promise.all(Array.from({ length: 3 }, () => context.request.post(api + '/contents/text', { headers: { Origin: base }, data: requests[1] })))
  expect(replays.every(result => result.status() === 200)).toBe(true)
  for (const replay of replays) expect((await replay.json()).content_id).toBe(record.content_id)
  await page.getByRole('link', { name: 'Abrir contenido registrado', exact: true }).click()
  await expect(page.getByTestId('registered-text')).toHaveText(sample, { useInnerText: false })
  expect(await page.getByTestId('registered-text').textContent()).toBe(sample)
  await page.reload()
  expect(await (await page.context().request.get(api + '/contents/' + record.content_id)).json()).toMatchObject({ raw_text: sample, content_id: record.content_id, analysis_status: 'PENDING' })
  await expect(page.getByTestId('registered-text')).toBeVisible()
  expect(await page.getByTestId('registered-text').textContent()).toBe(sample)
  expect(await page.evaluate(() => (window as unknown as { hu07Executed?: boolean }).hu07Executed)).toBeUndefined()
  expect(await page.locator('.registered-text script, .registered-text b').count()).toBe(0)
  await capture(page, 'detalle')
  await page.getByRole('link', { name: 'Continuar al procesamiento' }).click()
  await expect(page.getByRole('heading', { name: 'Caso registrado, PLN pendiente' })).toBeVisible()
  await expect(page.getByText('PENDING', { exact: true })).toBeVisible()
  await page.reload()
  await expect(page.getByTestId('registered-text')).toBeVisible()
  await capture(page, 'pendiente')
  await logout(page)
  await page.goto(base + '/contenidos/' + record.content_id)
  await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  expect((await context.request.get(api + '/contents/' + record.content_id)).status()).toBe(401)
  expect(errors).toEqual([])
})

test('HU-07: propiedad privada, URL directa y permisos reales de los tres perfiles', async ({ page, context }) => {
  await login(page, 'VERIFIER')
  const created = await context.request.post(api + '/contents/text', { headers: { Origin: base }, data: { raw_text: 'Fixture privada HU-07 en esquema aislado.', idempotency_key: crypto.randomUUID() } })
  expect(created.status()).toBe(201)
  const record = await created.json()
  await logout(page)
  await login(page, 'VERIFIER2')
  expect((await context.request.get(api + '/contents/' + record.content_id)).status()).toBe(404)
  await page.goto(base + '/contenidos/' + record.content_id)
  await expect(page.getByRole('alert')).toHaveText(/Contenido no disponible/)
  await expect(page.getByTestId('registered-text')).toHaveCount(0)
  await logout(page)
  for (const role of ['SUPERVISOR', 'ADMIN']) {
    await login(page, role)
    expect((await context.request.get(api + '/contents/' + record.content_id)).status()).toBe(403)
    expect((await context.request.post(api + '/contents/text', { headers: { Origin: base }, data: { raw_text: 'No autorizado', idempotency_key: crypto.randomUUID() } })).status()).toBe(403)
    await page.goto(base + '/nuevo-analisis')
    await expect(page.getByRole('heading', { name: 'Acceso no autorizado' })).toBeVisible()
    await expect(page.getByLabel('Contenido textual')).toHaveCount(0)
    await logout(page)
  }
})
