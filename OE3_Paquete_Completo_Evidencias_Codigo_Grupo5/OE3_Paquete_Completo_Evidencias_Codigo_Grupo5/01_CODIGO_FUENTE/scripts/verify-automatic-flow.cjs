// One authorized real-browser registration. Never repeats an uncertain attempt.
const fs = require('node:fs')
const { chromium } = require('../frontend/node_modules/@playwright/test')
if (process.env.TP1_REAL_UI_AUTHORIZED !== 'ONE_DELIBERATE_RUN') process.exit(2)
const flowName = process.env.TP1_FLOW_NAME || 'automatic-analysis-flow'
if (!/^automatic-analysis-flow(?:-\d+)?$/.test(flowName)) process.exit(2)
const manifest = '.local/' + flowName + '.json'
if (fs.existsSync(manifest)) throw new Error('Existing attempt retained; do not retry automatically')
const state = { run_requests: 0, direct_cloud_requests: 0 }
const save = () => fs.writeFileSync(manifest, JSON.stringify(state, null, 2))
;(async () => {
  const browser = await chromium.launch()
  const context = await browser.newContext({ viewport: { width: 1280, height: 960 } })
  const page = await context.newPage()
  const base = 'http://127.0.0.1:5173'
  page.on('request', request => {
    if (request.url().includes('services.ai.azure.com')) state.direct_cloud_requests++
    if (request.url().endsWith('/run') && request.method() === 'POST') {
      state.run_requests++; state.run_requested_at = new Date().toISOString(); save()
    }
  })
  try {
    await page.goto(base + '/ingresar')
    await page.getByLabel('Correo electrónico').fill(process.env.TP1_REAL_EMAIL)
    await page.getByLabel('Contraseña').fill(process.env.TP1_REAL_PASSWORD)
    await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
    await page.getByText('Sesión iniciada correctamente.').waitFor()
    await page.getByRole('navigation').getByRole('link', { name: 'Nuevo análisis', exact: true }).click()
    await page.getByLabel('Contenido textual').fill('Una publicación vecinal anuncia un taller gratuito de lectura para el sábado a las 10:00 en la biblioteca del barrio. Incluye dirección y contacto, pero no adjunta confirmación del organizador.')
    const registered = page.waitForResponse(r => r.url().endsWith('/contents/text') && r.request().method() === 'POST')
    const completed = page.waitForResponse(r => r.url().endsWith('/run') && r.request().method() === 'POST', { timeout: 75000 })
    state.registration_requested_at = new Date().toISOString(); save()
    await page.getByRole('button', { name: 'Registrar contenido', exact: true }).click()
    const record = await (await registered).json()
    state.analysis_id = record.analysis_id; state.analysis_code = record.analysis_code; state.content_id = record.content_id; save()
    const response = await completed
    state.run_http_status = response.status()
    const result = await response.json()
    state.application_status = result.application_status
    state.normalization_status = result.normalization_status
    if (result.normalized_result_available) {
      await page.waitForURL(url => url.pathname === '/resultado' && url.searchParams.get('analisis') === record.analysis_id)
      await page.getByTestId('priority-score').waitFor()
      state.automatic_result_navigation = true
      state.priority = await page.getByTestId('recommended-priority').textContent()
      state.score = await page.getByTestId('priority-score').textContent()
      await page.reload()
      await page.getByTestId('priority-score').waitFor()
      state.reload_preserved = state.score === await page.getByTestId('priority-score').textContent()
    } else {
      state.automatic_result_navigation = false
      state.error_code = result.error_code || result.normalization_error_code
    }
    await page.screenshot({ path: 'docs/evidencias/' + flowName + '-result-1280.png', fullPage: true })
    await page.goto(base + '/procesamiento?contenido=' + record.content_id)
    await page.getByTestId('inference-state').waitFor()
    state.reopen_did_not_resend = state.run_requests === 1
    if (state.run_requests !== 1 || state.direct_cloud_requests !== 0) throw new Error('Unexpected request count')
    save()
  } finally {
    await context.request.post('http://127.0.0.1:18080/api/v1/auth/logout', { headers: { Origin: base } }).catch(() => {})
    await browser.close()
  }
})().catch(() => { save(); console.error('Automatic flow incomplete; preserve state and never retry automatically.'); process.exitCode = 1 })
