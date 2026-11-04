import { spawnSync } from 'node:child_process'
import { expect, it } from 'vitest'

it('HU-01 E2: el build rechaza URL de API ausente sin imprimir valores privados', () => {
  const result = spawnSync(process.execPath, ['node_modules/vite/bin/vite.js', 'build'], {
    env: { ...process.env, VITE_API_BASE_URL: '' }, encoding: 'utf8',
  })
  expect(result.status).not.toBe(0)
  expect(result.stderr).toContain('Falta VITE_API_BASE_URL')
  expect(result.stderr).not.toContain('postgresql+psycopg://')
})
