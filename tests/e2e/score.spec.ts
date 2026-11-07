// Real Chromium/FastAPI/PostgreSQL. Only external inference is the explicit loopback HTTP double.
import { test, expect } from '../../frontend/node_modules/@playwright/test'
import type { Page } from '../../frontend/node_modules/@playwright/test'
const base=process.env.AUTH_E2E_BASE_URL!
const api='http://127.0.0.1:18081/api/v1'
const credentials=JSON.parse(process.env.AUTH_E2E_CREDENTIALS||'{}')
async function login(page:Page,role='VERIFIER') {
  await page.goto(base+'/ingresar');await page.getByLabel('Correo electrónico').fill(credentials[role].email);await page.getByLabel('Contraseña').fill(credentials[role].password)
  await page.getByRole('button',{name:'Ingresar',exact:true}).click();await expect(page.getByText('Sesión iniciada correctamente.')).toBeVisible()
}
async function logout(page:Page) {
  const revoked=page.waitForResponse(r=>r.url().endsWith('/auth/logout')&&r.request().method()==='POST')
  await page.getByRole('button',{name:'Cerrar sesión',exact:true}).click();expect((await revoked).status()).toBe(204)
  await expect(page.getByRole('button',{name:'Ingresar',exact:true})).toBeVisible()
}
async function navigate(page:Page,label:string) {
  const menu=page.getByRole('button',{name:'Menú',exact:true});if(await menu.isVisible())await menu.click()
  await page.getByRole('navigation').getByRole('link',{name:label==='Bandeja'?/^Bandeja/:label,exact:label!=='Bandeja'}).click()
}
async function create(page:Page,marker:string,run=true) {
  await navigate(page,'Nuevo análisis');await page.getByLabel('Contenido textual').fill(`TEXTO FICTICIO HU-15. ${marker}. Material controlado, sin inferencia real.`)
  const saved=page.waitForResponse(r=>r.url().endsWith('/contents/text')&&r.request().method()==='POST')
  await page.getByRole('button',{name:'Registrar contenido',exact:true}).click();const record=await(await saved).json()
  if(run){await page.getByRole('link',{name:'Continuar al procesamiento'}).click();const done=page.waitForResponse(r=>r.url().endsWith('/run'));await page.getByRole('button',{name:'Solicitar procesamiento',exact:true}).click();expect((await done).status()).toBe(200)}
  return record
}
async function score(page:Page,value:number) {
  const output=page.getByTestId('priority-score')
  await expect(output).toHaveCount(1);await expect(output).toBeVisible();await expect(output).toHaveText(`${value} de 100`)
  await expect(output).toHaveAccessibleName('Puntaje de priorización');await expect(output).not.toContainText('%')
  await expect(page.getByText(/No representa una probabilidad o porcentaje de falsedad ni certeza factual/)).toBeVisible()
  await expect(page.locator('.priority-card').getByText(/SIN INFERENCIA REAL/)).toBeVisible()
  await expect.poll(async()=>{try{return await output.evaluate(e=>{
    if(!e.isConnected)return 0
    const s=getComputedStyle(e),bg=getComputedStyle(e.parentElement!)
    const lum=(c:string)=>{const v=(c.match(/[\d.]+/g)||['0','0','0']).slice(0,3).map(Number).map(x=>{const a=x/255;return a<=.04045?a/12.92:((a+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]}
    if(!s.color||!bg.backgroundColor)return 0;const a=lum(s.color),b=lum(bg.backgroundColor);return(Math.max(a,b)+.05)/(Math.min(a,b)+.05)
  })}catch{return 0}}).toBeGreaterThanOrEqual(4.5)
}
async function capture(page:Page,label:string) {
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
  for(const loc of [page.getByTestId('priority-score'),page.getByTestId('analysis-code')])if(await loc.count())expect(await loc.evaluate(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&e.scrollWidth<=e.clientWidth})).toBe(true)
  for(const a of await page.locator('a.text-link').all())expect((await a.boundingBox())!.height).toBeGreaterThanOrEqual(44)
  await page.screenshot({path:`docs/evidencias/hu15-${label}-${page.viewportSize()!.width}.png`,fullPage:true})
}

test('HU-15 CA01/03 E1: 0,1,75,99,100 reales, recarga y prioridad independiente',async({page,context})=>{
  await login(page);let runs=0;page.on('request',r=>{if(r.method()==='POST'&&r.url().endsWith('/run'))runs++})
  for(const [marker,value,label] of [['HU15_ZERO',0,'Alta'],['HU15_ONE',1,'Alta'],['HU15_75',75,'Media'],['HU15_99',99,'Baja'],['HU15_100',100,'Baja']] as const){
    const record=await create(page,marker);await page.getByRole('link',{name:'Ver resultado del análisis'}).click();await score(page,value)
    await expect(page.getByTestId('recommended-priority')).toHaveText(label);await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
    await expect(page.getByTestId('analysis-created-at')).toHaveAttribute('datetime',record.analysis_created_at)
    if([0,75,100].includes(value))await capture(page,'score-'+value)
    await page.reload();await score(page,value)
    const summary=page.locator('summary');await summary.focus();await page.keyboard.press('Tab');await page.keyboard.press('Shift+Tab');await expect(summary).toBeFocused()
    expect(await summary.evaluate(e=>parseFloat(getComputedStyle(e).outlineWidth))).toBeGreaterThanOrEqual(2)
    await page.keyboard.press('Enter');await expect(page.getByTestId('normalized-document')).toBeVisible();await expect(page.getByTestId('normalized-document')).toContainText(`"priority_score": ${value}`)
    const stored=await context.request.get(api+'/analyses/'+record.analysis_id+'/normalized-result');expect(stored.status()).toBe(200);expect((await stored.json()).priority_score).toBe(value)
  }
  expect(runs).toBe(5)
})

test('HU-15 CA02 E3: fila individual, detalle y Resultado conservan 75, identidad y raw',async({page,context})=>{
  await login(page);const record=await create(page,'HU15_75');const path=api+'/analyses/'+record.analysis_id
  const original=(await(await context.request.get(path+'/technical-result')).json()).unvalidated_output
  let runs=0;page.on('request',r=>{if(r.method()==='POST'&&(r.url().endsWith('/run')||r.url().endsWith('/normalize')))runs++})
  await navigate(page,'Bandeja');await page.getByLabel('Código del análisis').fill(record.analysis_code);await page.getByRole('button',{name:'Consultar código'}).click()
  await expect(page.getByRole('table',{name:'Resultado de consulta individual por código'})).toBeVisible();await score(page,75);await page.reload();await score(page,75);await capture(page,'consulta-individual')
  await page.getByRole('link',{name:'Abrir detalle del análisis'}).click();await expect(page.getByRole('heading',{name:'Contenido registrado',exact:true})).toBeVisible();await score(page,75)
  await expect(page.getByTestId('registered-text')).toContainText('HU15_75');await page.reload();await score(page,75)
  await page.getByRole('link',{name:'Ver resultado del análisis'}).click();await score(page,75);await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code)
  await expect(page.getByTestId('analysis-created-at')).toHaveAttribute('datetime',record.analysis_created_at)
  expect((await(await context.request.get(path+'/technical-result')).json()).unvalidated_output).toBe(original);expect(runs).toBe(0)
})

test('HU-15 CA04 E2: pendiente e inválido conservados sin puntaje numérico final',async({page,context})=>{
  await login(page)
  for(const[marker,run,status]of[['HU15_PENDING',false,'NOT_STARTED'],['HU13_SCORE_BAD',true,'INVALID']]as const){
    const record=await create(page,marker,run);await page.goto(base+'/resultado?analisis='+record.analysis_id)
    await expect(page.getByText('Estado de normalización: '+status)).toBeVisible();await expect(page.getByTestId('priority-score')).toHaveCount(0)
    await expect(page.getByText('Sin puntaje validado disponible',{exact:true})).toBeVisible();await expect(page.getByText(/La ausencia de puntaje no equivale a cero/)).toBeVisible()
    await expect(page.getByTestId('analysis-code')).toHaveText(record.analysis_code);await capture(page,run?'invalido':'pendiente');await page.reload()
    await expect(page.getByText('Sin puntaje validado disponible',{exact:true})).toBeVisible()
    const statusResponse=await context.request.get(api+'/analyses/'+record.analysis_id+'/status');expect((await statusResponse.json()).priority_score).toBeNull()
    expect((await context.request.get(api+'/analyses/'+record.analysis_id+'/normalized-result')).status()).toBe(409)
  }
})

test('HU-15: score privado, sesión/roles/propiedad y logout reales',async({page,context})=>{
  await login(page);const record=await create(page,'HU15_75')
  const paths=['/analyses/'+record.analysis_id+'/normalized-result','/analyses/'+record.analysis_id+'/status','/analyses/by-code/'+record.analysis_code,'/contents/'+record.content_id]
  await logout(page);for(const path of paths)expect((await context.request.get(api+path)).status()).toBe(401)
  await page.goto(base+'/resultado?analisis='+record.analysis_id);await expect(page.getByRole('button',{name:'Ingresar',exact:true})).toBeVisible()
  for(const role of ['ADMIN','SUPERVISOR','VERIFIER2']){
    await login(page,role)
    for(const path of paths){const r=await context.request.get(api+path);expect(r.status()).toBe(role==='VERIFIER2'?404:403);expect(await r.text()).not.toContain('priority_score');expect(r.headers()['cache-control']).toBe('no-store')}
    await logout(page)
  }
})
