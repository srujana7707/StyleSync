import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode }) => {
  const { API_BASE_URL } = loadEnv(mode, process.cwd(), 'API_')
  return {
    plugins: [react(), tailwindcss()],
    server: {
      host: '127.0.0.1',
      port: 5173,
      strictPort: true,
      proxy: {
        '/api/': {
          target: API_BASE_URL || 'http://127.0.0.1:8000',
          rewrite: path => path.replace(/^\/api/, ''),
        },
      },
    },
  }
})
