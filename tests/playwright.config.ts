import { defineConfig } from '../frontend/node_modules/@playwright/test'
import path from 'node:path'

export default defineConfig({
  testDir: './e2e', workers: 1,
  testMatch: '**/foundation.spec.ts',
  reporter: [['list'], ['junit', { outputFile: path.resolve(__dirname, '../docs/evidencias/e2e-tests.xml') }]],
  use: { headless: true, trace: 'retain-on-failure' },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1280, height: 900 } } },
    { name: 'mobile', use: { viewport: { width: 390, height: 844 } } },
  ],
})
