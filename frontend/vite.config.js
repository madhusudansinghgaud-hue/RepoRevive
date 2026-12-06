import { defineConfig } from 'vite';

// Allow the dev server and API proxy to be moved when the default ports are
// already taken (for example by another local project).
const apiTarget = process.env.VITE_API_TARGET || 'http://127.0.0.1:8000';
const devPort = Number(process.env.VITE_PORT) || 5173;

export default defineConfig({
  server: {
    port: devPort,
    host: '127.0.0.1',
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true
      }
    }
  }
});
