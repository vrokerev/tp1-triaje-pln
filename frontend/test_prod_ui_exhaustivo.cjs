const fs = require('fs');
const path = require('path');
const { chromium } = require('./node_modules/playwright');

const URL_FRONT = 'https://tp1-triaje-pln.vercel.app';
const PASS = 'Tp1Demo2026!';

// Crear un PDF mínimo válido temporal para probar HU-09 en Azure Blob
const pdfPath = path.join(__dirname, 'tmp_test_hu09.pdf');
const pdfBytes = Buffer.from(
  '%PDF-1.4\n1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n' +
  '2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n' +
  '3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj\n' +
  '4 0 obj<< /Length 44 >>stream\nBT /F1 12 Tf 10 100 Td (Noticia prueba PDF) Tj ET\nendstream\nendobj\n' +
  '5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n' +
  'xref\n0 6\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000241 00000 n \n0000000334 00000 n \n' +
  'trailer<< /Size 6 /Root 1 0 R >>\nstartxref\n402\n%%EOF\n'
);
fs.writeFileSync(pdfPath, pdfBytes);

(async () => {
  let browser;
  try {
    browser = await chromium.launch({ headless: true, channel: 'chrome' });
  } catch {
    browser = await chromium.launch({ headless: true, channel: 'msedge' });
  }

  const out = {};
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();

  // Login
  await page.goto(`${URL_FRONT}/ingresar`, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.fill('input[type="email"]', 'verificador@tp1.pe');
  await page.fill('input[type="password"]', PASS);
  await page.click('button[type="submit"]');
  await page.waitForTimeout(3000);
  out.login = !page.url().includes('/ingresar');

  // 1. Texto corto + Foundry
  await page.goto(`${URL_FRONT}/nuevo-analisis`, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1000);
  await page.fill('textarea', 'El agua con limón cura el cáncer en 24 horas, confirmado por la OMS.');
  await page.locator('form').nth(0).locator('button[type="submit"]').click();
  await page.waitForTimeout(3000);
  if (await page.locator('a:has-text("Continuar al procesamiento")').count() > 0) {
    await page.click('a:has-text("Continuar al procesamiento")');
    await page.waitForTimeout(1500);
  }
  if (await page.locator('button:has-text("Solicitar procesamiento")').count() > 0) {
    await page.click('button:has-text("Solicitar procesamiento")');
    await page.waitForTimeout(10000);
    const t = await page.textContent('body');
    out.texto_corto = t.includes('VALID') ? 'VALID' : t.includes('INVALID') ? 'INVALID' : 'OTHER';
  }

  // 2. Enlace real El Comercio + Foundry
  await page.goto(`${URL_FRONT}/nuevo-analisis`, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1000);
  if (await page.locator('button:has-text("Enlace")').count() > 0) {
    await page.locator('button:has-text("Enlace")').first().click();
    await page.waitForTimeout(300);
  }
  const urlInput = page.locator('input[type="url"]');
  if (await urlInput.count() > 0) {
    await urlInput.fill('https://elcomercio.pe/politica/renovacion-popular-apela-proclamacion-de-jeanette-alonzo-los-argumentos-con-los-que-piden-que-lopez-aliaga-sea-alcalde-de-lima-noticia/');
    await urlInput.locator('xpath=ancestor::form').locator('button[type="submit"]').click();
    await page.waitForTimeout(5000);
    if (await page.locator('a:has-text("Continuar al procesamiento")').count() > 0) {
      await page.click('a:has-text("Continuar al procesamiento")');
      await page.waitForTimeout(1500);
    }
    if (await page.locator('button:has-text("Solicitar procesamiento")').count() > 0) {
      await page.click('button:has-text("Solicitar procesamiento")');
      await page.waitForTimeout(12000);
      const t = await page.textContent('body');
      out.enlace_elcomercio = t.includes('VALID') ? 'VALID' : t.includes('INVALID') ? 'INVALID' : 'OTHER';
    }
  }

  // 3. Archivo PDF -> Azure Blob Storage
  await page.goto(`${URL_FRONT}/nuevo-analisis`, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1000);
  if (await page.locator('button:has-text("Archivo")').count() > 0) {
    await page.locator('button:has-text("Archivo")').first().click();
    await page.waitForTimeout(300);
  }
  const fileInput = page.locator('input[type="file"]');
  if (await fileInput.count() > 0) {
    await fileInput.setInputFiles(pdfPath);
    await fileInput.locator('xpath=ancestor::form').locator('button[type="submit"]').click();
    await page.waitForTimeout(5000);
    const t = await page.textContent('body');
    out.pdf_azure_blob = t.includes('AN-') ? 'UPLOADED_OK' : 'FAILED';
  }

  await ctx.close();
  await browser.close();
  fs.unlinkSync(pdfPath);
  console.log('EXHAUSTIVO_UI=' + JSON.stringify(out));
})();
