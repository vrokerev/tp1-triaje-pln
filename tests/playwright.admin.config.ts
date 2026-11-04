import { defineConfig } from '../frontend/node_modules/@playwright/test'
import path from 'node:path'

export default defineConfig({
  testDir: './e2e', testMatch: '**/admin.spec.ts', workers: 1,
  reporter: [['list'], ['junit', { outputFile: path.resolve(__dirname, '../docs/evidencias/hu04-e2e-tests.xml') }]],
  use: { headless: true, trace: 'off', video: 'off', screenshot: 'off' },
  projects: [
    { name: 'admin-desktop', use: { viewport: { width: 1280, height: 900 } } },
    { name: 'admin-mobile', use: { viewport: { width: 390, height: 844 } } },
  ],
})
