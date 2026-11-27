// Credenciales solo en memoria del proceso. No se graban trazas ni formularios.
import { chromium } from '../frontend/node_modules/@playwright/test/index.mjs'

const accounts = JSON.parse(process.env.TP1_PRIVATE_DEMO_ACCOUNTS || '[]')
const browser = await chromium.launch({ headless: true })
const routes = { VERIFIER: '/verificacion', SUPERVISOR: '/supervision', ADMIN: '/administracion' }
const results = []
try {
  for (const account of accounts) {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } })
    try {
      const page = await context.newPage()
      await page.goto('http://127.0.0.1:5173/ingresar')
      await page.getByLabel('Correo electrónico').fill(account.correo)
      await page.getByLabel('Contraseña').fill(account.contraseña)
      await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
      await page.waitForURL('http://127.0.0.1:5173' + routes[account.codigo_rol])
      await page.getByText('Sesión iniciada correctamente.').waitFor()
      if (account.codigo_rol === 'ADMIN') {
        await page.getByRole('heading', { name: 'Usuarios y roles', exact: true }).waitFor()
        await page.getByRole('combobox').first().waitFor()
        if (accounts.length > 3) {
          await page.getByRole('heading', { name: 'Supervisores y verificadores', exact: true }).waitFor()
          await page.getByRole('combobox', { name: 'Supervisor para demo.verificador@tp1.invalid', exact: true }).waitFor()
        }
        await page.screenshot({ path: `docs/evidencias/${process.env.TP1_DEMO_SCREENSHOT_PREFIX || 'hu04'}-demo-admin-local.png`, fullPage: true })
      } else {
        await page.goto('http://127.0.0.1:5173/administracion')
        await page.getByRole('heading', { name: 'Acceso no autorizado', exact: true }).waitFor()
      }
      await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
      await page.getByRole('button', { name: 'Ingresar', exact: true }).waitFor()
      results.push({ role: account.codigo_rol, login: true, route: true, logout: true })
    } finally { await context.close() }
  }
  process.stdout.write(JSON.stringify(results))
} catch {
  // Ni el mensaje de Playwright ni los parámetros de una acción con contraseña salen del proceso.
  process.stderr.write('No se pudo verificar la demostración en navegador.\n')
  process.exitCode = 1
} finally { await browser.close() }
