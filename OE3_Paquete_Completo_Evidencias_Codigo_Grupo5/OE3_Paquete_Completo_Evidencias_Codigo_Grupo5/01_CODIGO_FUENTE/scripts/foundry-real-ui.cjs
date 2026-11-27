// Browser driver invoked only by verify-hu12-cloud.py after explicit authorization.
const fs = require('node:fs')
const { chromium } = require('../frontend/node_modules/@playwright/test')
if (process.env.TP1_REAL_UI_AUTHORIZED !== 'ONE_DELIBERATE_RUN') process.exit(2)
const file = process.env.TP1_REAL_CASE_FILE
const prefix = process.env.TP1_REAL_EVIDENCE_PREFIX || 'hu12-foundry-real'
if (!/^[a-z0-9-]+$/.test(prefix)) process.exit(2)
const base = 'http://127.0.0.1:5173', api = 'http://127.0.0.1:18080/api/v1'
let state = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : {}
function save() { fs.writeFileSync(file, JSON.stringify(state, null, 2)) }
;(async () => {
  const browser = await chromium.launch()
  const context = await browser.newContext({ viewport: { width: 1280, height: 960 } })
  const page = await context.newPage()
  let directCloudRequests = 0
  page.on('request', r => { if (r.url().includes('services.ai.azure.com')) directCloudRequests++ })
  try {
    await page.goto(base + '/ingresar')
    await page.getByLabel('Correo electrónico').fill(process.env.TP1_REAL_EMAIL)
    await page.getByLabel('Contraseña').fill(process.env.TP1_REAL_PASSWORD)
    await page.getByRole('button', { name: 'Ingresar', exact: true }).click()
    await page.getByText('Sesión iniciada correctamente.').waitFor()
    if (!state.analysis_id) {
      if (state.registration_requested_at) throw new Error('UNCERTAIN_REGISTRATION_NO_RETRY')
      await page.getByRole('navigation').getByRole('link', { name: 'Nuevo análisis', exact: true }).click()
      await page.getByLabel('Contenido textual').fill(process.env.TP1_REAL_TEXT || 'TEXTO FICTICIO ORIGINAL PARA PRUEBA FOUNDRY DE TESIS. Una publicación inventada afirma que una universidad cerrará todas sus sedes mañana, pero no identifica una fuente oficial ni proporciona documentos verificables. No es una noticia real ni contiene datos personales.')
      const saved = page.waitForResponse(r => r.url().endsWith('/contents/text') && r.request().method() === 'POST')
      state.registration_requested_at = new Date().toISOString(); save()
      await page.getByRole('button', { name: 'Registrar contenido', exact: true }).click()
      const response = await saved
      if (response.status() !== 201) throw new Error('REGISTRATION_NOT_CONFIRMED')
      const record = await response.json()
      for (const k of ['analysis_id','content_id','analysis_code','analysis_created_at']) state[k] = record[k]
      save()
    }
    await page.goto(base + '/procesamiento?contenido=' + state.content_id)
    const before = await (await context.request.get(api + '/analyses/' + state.analysis_id + '/status')).json()
    if (before.provider_mode !== 'MICROSOFT_FOUNDRY') throw new Error('REAL_PROVIDER_REQUIRED')
    if (!state.run_requested_at && before.transport_status === 'NOT_STARTED') {
      state.run_requested_at = new Date().toISOString(); save() // No automatic repeat after uncertainty.
      const completed = page.waitForResponse(r => r.url().endsWith('/run') && r.request().method() === 'POST', { timeout: 75000 })
      await page.getByRole('button', { name: 'Solicitar procesamiento', exact: true }).click()
      state.run_http_status = (await completed).status(); save()
    }
    const path = api + '/analyses/' + state.analysis_id
    const final = await (await context.request.get(path + '/status')).json()
    state.transport_status = final.transport_status
    state.normalization_status = final.normalization_status
    state.identity_preserved = final.analysis_code === state.analysis_code && final.analysis_created_at === state.analysis_created_at
    await page.getByTestId('inference-state').waitFor()
    await page.evaluate(() => window.scrollTo(0, 0))
    await page.screenshot({ path: 'docs/evidencias/' + prefix + '-procesamiento-1280.png', fullPage: true })
    await page.goto(base + '/resultado?analisis=' + state.analysis_id)
    await page.getByTestId('analysis-code').waitFor()
    if (final.normalized_result_available) {
      await page.getByTestId('priority-score').waitFor()
      state.ui_priority = await page.getByTestId('recommended-priority').textContent()
      state.ui_score = await page.getByTestId('priority-score').textContent()
      await page.reload(); await page.getByTestId('priority-score').waitFor()
      state.reload_preserved = state.ui_priority === await page.getByTestId('recommended-priority').textContent() && state.ui_score === await page.getByTestId('priority-score').textContent()
    } else {
      await page.getByText('Sin puntaje validado disponible', { exact: true }).waitFor()
      state.no_definitive_score = await page.getByTestId('priority-score').count() === 0
    }
    await page.screenshot({ path: 'docs/evidencias/' + prefix + '-resultado-1280.png', fullPage: true })
    await page.setViewportSize({ width: 390, height: 960 })
    await page.screenshot({ path: 'docs/evidencias/' + prefix + '-resultado-390.png', fullPage: true })
    state.direct_browser_cloud_requests = directCloudRequests
    state.browser_flow_verified = state.identity_preserved && directCloudRequests === 0
    save()
  } finally {
    await context.request.post(api + '/auth/logout', { headers: { Origin: base } }).catch(() => {})
    await browser.close()
  }
})().catch(() => { console.error('Real browser flow incomplete; no automatic retry. Inspect private state and safe API status.'); process.exitCode = 1 })
