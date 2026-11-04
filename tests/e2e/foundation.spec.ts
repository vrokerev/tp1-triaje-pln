import { test, expect } from '../../frontend/node_modules/@playwright/test'

test('HU-01: frontend → FastAPI → PostgreSQL migrado, sin respuestas simuladas', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await page.goto('http://127.0.0.1:5173/estado')
  await expect(page.getByRole('heading', { name: 'Entorno conectado' })).toBeVisible()
  await page.getByRole('button', { name: 'Comprobar conexión' }).click()
  await expect(page.getByRole('heading', { name: 'Entorno conectado' })).toBeVisible()
  await expect(page.getByText('Todavía no están disponibles.', { exact: false })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  expect(errors).toEqual([])
  const size = page.viewportSize()!
  await page.screenshot({ path: `docs/evidencias/frontend-${size.width}.png`, fullPage: true })
})
