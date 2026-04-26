import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src')
    }
  },
  server: {
    // Включаем поллинг для стабильного Hot Reload в Docker (особенно на Windows/Mac)
    watch: {
      usePolling: true,
      interval: 100 // проверять файлы каждые 100мс
    },
    // Разрешаем Vite отвечать на запросы извне
    host: true,
    strictPort: true
  }
})