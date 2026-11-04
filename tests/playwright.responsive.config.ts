import { defineConfig } from '../frontend/node_modules/@playwright/test'
import path from 'node:path'

export default defineConfig({
  testDir: './e2e', testMatch: '**/responsive.spec.ts', workers: 1, timeout: 60000,
  reporter: [['list'], ['junit', { outputFile: path.resolve(__dirname, '../docs/evidencias/hu06-e2e-tests.xml') }]],
  use: { headless: true, trace: 'off', video: 'off', screenshot: 'off' },
  projects: [
    ...[360, 390, 768, 1280, 1440].map(width => ({ name: `responsive-${width}`, use: { viewport: { width, height: 960 } } })),
    // Reflujo equivalente a 1440×960 con zoom 200%; no modifica el zoom nativo del navegador.
    { name: 'reflow-200-equivalent', use: { viewport: { width: 720, height: 480 }, deviceScaleFactor: 2 } },
  ],
})
