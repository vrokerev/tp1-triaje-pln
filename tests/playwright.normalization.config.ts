import { defineConfig } from '../frontend/node_modules/@playwright/test'
import path from 'node:path'
export default defineConfig({
  testDir: './e2e', testMatch: '**/normalization.spec.ts', workers: 1, timeout: 90000,
  reporter: [['list'], ['junit', { outputFile: path.resolve(__dirname, '../docs/evidencias/hu13-e2e-tests.xml') }]],
  use: { headless: true, trace: 'off', video: 'off', screenshot: 'off' },
  projects: [360, 390, 768, 1280, 1440].map(width => ({ name: `normalization-${width}`, use: { viewport: { width, height: 960 } } })),
})
