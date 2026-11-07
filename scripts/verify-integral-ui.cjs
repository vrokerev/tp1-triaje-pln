// Read-only review of retained principal/demo data: only login/logout may use POST.
const fs = require('node:fs')
const { chromium } = require('../frontend/node_modules/@playwright/test')
;(async () => {
  const browser = await chromium.launch()
  const results = []
  try {
    for (const [name, base, api, expected] of [
      ['principal', 'http://127.0.0.1:5173', 'http://127.0.0.1:18080/api/v1', Number(process.env.TP1_EXPECTED_MAIN || 16)],
      ['demo-controlada', 'http://127.0.0.1:5176', 'http://127.0.0.1:18084/api/v1', 18],
    ]) {
      const context = await browser.newContext()
      const page = await context.newPage()
      let mutations = 0, cloud = 0
      page.on('request', request => {
        if (request.method() !== 'GET' && !/\/auth\/(login|logout)$/.test(request.url()) && request.method() !== 'OPTIONS') mutations++
        if (/services\.ai\.azure\.com/.test(request.url())) cloud++
      })
      await page.goto(base + '/ingresar')
      await page.getByLabel('Correo electrónico').fill(process.env.TP1_REVIEW_EMAIL)
      await page.getByLabel('Contraseña').fill(process.env.TP1_REVIEW_PASSWORD)
      await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
      await page.getByText('Sesión iniciada correctamente.').waitFor()
      const response = await context.request.get(api + '/analyses/records')
      if (response.status() !== 200) throw new Error('COLLECTION_UNAVAILABLE')
      const data = await response.json()
      if (data.total !== expected || data.items.length !== 10) throw new Error('UNEXPECTED_PRESERVED_COLLECTION')
      for (const width of [360,390,768,1280,1440]) {
        await page.setViewportSize({ width, height: 960 })
        for (const route of ['bandeja', 'historial']) {
          await page.goto(base + '/' + route)
          await page.getByRole('table', { name: route === 'bandeja' ? 'Registros propios de Bandeja' : 'Cronología de registros propios' }).waitFor()
          if (!await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)) throw new Error('PAGE_OVERFLOW')
          await page.screenshot({ path: `docs/evidencias/integral-${name}-${route}-${width}.png`, fullPage: true })
        }
      }
      const logout = await context.request.post(api + '/auth/logout', { headers: { Origin: base } })
      if (logout.status() !== 204 || mutations || cloud) throw new Error('READ_ONLY_OR_SESSION_CHECK_FAILED')
      results.push({ environment: name, records: data.total, page_size: data.items.length, widths: [360,390,768,1280,1440], direct_browser_cloud_requests: cloud, registration_processing_or_edit_calls: mutations, actual_data_retained: true })
      await context.close()
    }
    fs.writeFileSync('docs/evidencias/integral-actual-ui-verification.json', JSON.stringify({ reviewed_at: new Date().toISOString(), mode: 'READ_ONLY_EXISTING_DATA', real_inference_calls: 0, results }, null, 2) + '\n')
    process.stdout.write('Interfaz principal/demo: datos existentes, cinco anchos, sin nuevos registros ni inferencias.\n')
  } finally { await browser.close() }
})().catch(() => { process.stderr.write('Revisión UI no confirmada; no se imprimen credenciales ni respuestas privadas.\n'); process.exitCode = 1 })
