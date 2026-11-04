import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  try {
    const url = new URL(env.VITE_API_BASE_URL)
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) throw Error()
  } catch {
    throw new Error('Falta VITE_API_BASE_URL o es inválida. Revise frontend/.env; no incluya credenciales.')
  }
  return { plugins: [react()], test: { environment: 'jsdom', setupFiles: ['./tests/setup.ts'] } }
})
