import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'

const base = process.env.AUTH_E2E_BASE_URL!
const api = 'http://127.0.0.1:18081/api/v1'
const credentials = JSON.parse(process.env.AUTH_E2E_CREDENTIALS || '{}')
async function login(page: Page, role: string) {
  await page.goto(base + '/ingresar')
  await page.getByLabel('Correo electrónico').fill(credentials[role].email)
  await page.getByLabel('Contraseña').fill(credentials[role].password)
  await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
  await expect(page.getByText('Sesión iniciada correctamente.')).toBeVisible()
}

test('HU-05 E1/E3: asignación y reasignación persistidas desde interfaz', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await login(page, 'ADMIN')
  const section = page.getByRole('region', { name: 'Supervisores y verificadores', exact: true })
  const email = credentials.VERIFIER.email
  const select = section.getByRole('combobox', { name: `Supervisor para ${email}` })
  await expect(select).toBeVisible()
  const options = await select.locator('option').allTextContents()
  expect(options).toHaveLength(3)
  expect(options).toContain(credentials.SUPERVISOR.email)
  expect(options).toContain(credentials.SUPERVISOR2.email)
  const initial = await select.inputValue()
  for (const role of ['SUPERVISOR', 'SUPERVISOR2']) {
    const candidates = await (await page.context().request.get(api + '/users/supervision')).json()
    const supervisor = candidates.supervisors.find((u: { email: string }) => u.email === credentials[role].email)
    await select.selectOption(supervisor.id)
    await section.getByRole('button', { name: `Guardar supervisor de ${email}` }).click()
    await expect(section.getByRole('alertdialog')).toBeVisible()
    const response = page.waitForResponse(response => response.url().endsWith('/supervisor') && response.request().method() === 'PATCH')
    await section.getByRole('button', { name: 'Confirmar asignación', exact: true }).click()
    expect((await response).status()).toBe(200)
    await expect(section.getByRole('status').filter({ hasText: 'Supervisor actualizado' })).toBeVisible()
    await page.reload()
    await expect(select).toHaveValue(supervisor.id)
    await expect(section.getByTestId(`supervision-${email}`).locator('td').nth(1)).toHaveText(credentials[role].email)
    // HU-04 no puede degradar a un supervisor con verificadores vinculados.
    const invalidChange = await page.context().request.patch(api + `/users/${supervisor.id}/role`, { headers: { Origin: base }, data: { role: 'ADMIN' } })
    expect(invalidChange.status()).toBe(409)
  }
  if (!initial) expect(initial).toBe('') // Primera ejecución comienza sin relación.
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  await page.screenshot({ path: `docs/evidencias/hu05-supervision-${page.viewportSize()!.width}.png`, fullPage: true })
  expect(errors).toEqual([])
})

test('HU-05 E2: rol incompatible rechazado y relación conservada', async ({ page }) => {
  await login(page, 'ADMIN')
  const snapshot = await (await page.context().request.get(api + '/users/supervision')).json()
  const verifier = snapshot.verifiers[0]
  const admin = await (await page.context().request.get(api + '/auth/me')).json()
  for (const invalidId of [admin.id, verifier.id]) {
    const result = await page.context().request.patch(api + `/users/${verifier.id}/supervisor`, { headers: { Origin: base }, data: { supervisor_id: invalidId, expected_supervisor_id: verifier.supervisor_id } })
    expect(result.status()).toBe(422)
  }
  const current = await (await page.context().request.get(api + '/users/supervision')).json()
  expect(current.verifiers[0].supervisor_id).toBe(verifier.supervisor_id)
})

test('HU-05 CA05: jerarquía denegada para anónimo, verificador y supervisor', async ({ page }) => {
  expect((await page.context().request.get(api + '/users/supervision')).status()).toBe(401)
  for (const role of ['VERIFIER', 'SUPERVISOR']) {
    await login(page, role)
    expect((await page.context().request.get(api + '/users/supervision')).status()).toBe(403)
    const me = await (await page.context().request.get(api + '/auth/me')).json()
    expect((await page.context().request.patch(api + `/users/${me.id}/supervisor`, { headers: { Origin: base }, data: { supervisor_id: me.id, expected_supervisor_id: null } })).status()).toBe(403)
    await page.goto(base + '/administracion')
    await expect(page.getByRole('heading', { name: 'Acceso no autorizado' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Supervisores y verificadores' })).toHaveCount(0)
    await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
    await expect(page.getByRole('button', { name: 'Ingresar', exact: true })).toBeVisible()
  }
})
