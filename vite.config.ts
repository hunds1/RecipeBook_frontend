import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// В dev фронт ходит на /api, Vite проксирует это на FastAPI (порт 3000).
// Так не зависим от CORS при локальной разработке.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // Слушаем IPv4-loopback явно: иначе Vite может занять только ::1,
    // и http://localhost:5173 / http://127.0.0.1:5173 не открываются.
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:3000',
        changeOrigin: true,
      },
    },
  },
})
