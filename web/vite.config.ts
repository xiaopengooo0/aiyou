import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        // Use IPv4 explicitly. On Windows, Node may resolve localhost to ::1
        // while the local uvicorn process only listens on IPv4.
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        ws: true,
        // WebSocket 连接断开时自动重试代理
        configure: (proxy) => {
          proxy.on('error', (err) => {
            console.log('[Vite Proxy] error:', err.message)
          })
          proxy.on('proxyReqWs', (_proxyReq, _req, socket) => {
            socket.on('error', () => {
              // 后端未启动时静默处理，避免 Vite crash
            })
          })
        },
      },
    },
  },
})
