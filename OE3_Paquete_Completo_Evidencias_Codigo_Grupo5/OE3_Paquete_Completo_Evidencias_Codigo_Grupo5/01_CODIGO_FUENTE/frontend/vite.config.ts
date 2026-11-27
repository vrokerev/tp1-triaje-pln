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
  return {
    plugins: [react()],
    // En desarrollo, la API comparte el origen del navegador para conservar
    // la cookie de sesion al abrir localhost o 127.0.0.1.
    ...(mode === 'development' ? {
      define: { 'import.meta.env.VITE_API_BASE_URL': JSON.stringify('') },
      server: { proxy: { '/api/v1': { target: env.VITE_API_BASE_URL, changeOrigin: false } } },
    } : {}),
    test: { environment: 'jsdom', setupFiles: ['./tests/setup.ts'] },
  }
})
